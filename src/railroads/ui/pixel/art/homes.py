"""Houses, tenements, flats and skyscrapers: the homes of a town, built like models on a layout
and measured in metres by the house (parts.METRE). Houses are village and small-town houses of
plaster, brick, timber framing, boards and stone under roofs of blue tiles, slates and sheet;
tenements are town houses of the nineteenth century with shops under awnings and red roofs;
blocks of flats are six storeys of the 1930s to the 1960s under flat green roofs."""

import math
import random
from dataclasses import dataclass
from itertools import pairwise

from railroads.ui.pixel.art.painter import (
    BRICK,
    FLAT_ROOF,
    GLASS,
    METAL,
    RGB,
    WINDOW,
    Painter,
    Point,
    Sprite,
    Top,
    shade,
)
from railroads.ui.pixel.art.parts import (
    DOOR,
    LIT,
    METRE,
    SILL,
    _bands,
    _bar,
    _on_wall,
    _patch,
    _ridge,
    _turned,
)

STEP: RGB = (206, 200, 188)
CONCRETE: RGB = (176, 178, 182)
SOIL: RGB = (74, 64, 46)
TRODDEN: RGB = (146, 130, 92)

# How much darker the shaded wall of a block is than its lit one (Painter.box).
SHADED = 0.78

PLINTH: RGB = (146, 140, 130)
GUTTER: RGB = (128, 132, 136)
OAK: RGB = (84, 58, 40)
GERANIUM: RGB = (218, 44, 52)
PETUNIA: RGB = (232, 128, 184)
MARIGOLD: RGB = (240, 176, 48)
FOLIAGE: RGB = (60, 106, 48)
HEDGE: RGB = (54, 98, 46)
TERRACOTTA: RGB = (186, 100, 62)
BRASS: RGB = (226, 190, 96)
LOG: RGB = (182, 140, 92)
FIELDSTONE: RGB = (150, 142, 128)
PICKET: RGB = (238, 236, 228)
# What hangs inside a window, by chance: nothing, lace or a heavier curtain.
CURTAINS: tuple[RGB | None, ...] = (None, None, (222, 220, 210), (218, 206, 184), (186, 88, 78))

type Spot = tuple[float, float, float]


def _chimney_on(p: Painter, top: Top, rise: float, along: float, tall: float = 2) -> None:
    """A brick chimney with a dark cap standing on the ridge, `along` of the way to its front."""
    ridge_back, ridge_front = _ridge(top, rise)
    x = ridge_back[0] + (ridge_front[0] - ridge_back[0]) * along
    y = ridge_back[1] + (ridge_front[1] - ridge_back[1]) * along
    p.rect(x - 1, y - tall, x, y + 1, BRICK)
    p.line([(x - 1, y - tall - 1), (x, y - tall - 1)], shade(BRICK, 0.55))


def _foot(p: Painter, top: Top, height: float) -> None:
    """A dark line of shaded earth where a box's two front walls meet the ground."""
    left, front, right, _ = top
    feet = [_on_wall(left, front, 0, height), _on_wall(front, right, 0, height)]
    feet.append(_on_wall(front, right, 1, height))
    p.line([(x + 0.5, y + 0.5) for x, y in feet], SOIL)


def _outward(a: Point, b: Point, reach: float) -> Point:
    """How far to move over the ground to go `reach` straight out from the wall under the edge
    from `a` to `b`, lit or shaded."""
    across = abs(b[0] - a[0]) or 1
    return -2 * reach * (b[1] - a[1]) / across, reach / 2


def _doorstep(
    p: Painter, a: Point, b: Point, span: tuple[float, float], height: float, fill: RGB = STEP
) -> None:
    """A low step of stone on the ground before a door in the wall under the edge from `a` to
    `b`, lit on top with a darker riser."""
    near, far = _on_wall(a, b, span[0], height), _on_wall(a, b, span[1], height)
    dx, dy = _outward(a, b, 1.2)
    out = [(far[0] + dx, far[1] + dy), (near[0] + dx, near[1] + dy)]
    p.polygon([near, far, *out], fill, shade(fill, 0.6))
    p.line([(x, y + 0.6) for x, y in out], shade(fill, 0.62))


def _worn(
    p: Painter,
    a: Point,
    b: Point,
    span: tuple[float, float],
    height: float,
    reach: float = 3,
    fill: RGB = TRODDEN,
) -> None:
    """A patch of trodden earth or paving spreading `reach` out over the ground before the wall
    under the edge from `a` to `b`, from `span[0]` to `span[1]` of the way along it."""
    near, far = _on_wall(a, b, span[0], height), _on_wall(a, b, span[1], height)
    spread = (far[0] - near[0]) * 0.25, (far[1] - near[1]) * 0.25
    dx, dy = _outward(a, b, reach)
    out = [
        (far[0] + spread[0] + dx, far[1] + spread[1] + dy),
        (near[0] - spread[0] + dx, near[1] - spread[1] + dy),
    ]
    p.polygon([near, far, *out], fill)


@dataclass(frozen=True)
class Frame:
    """The ground round a block in metres as it shows on the screen: `u` along its lit wall from
    its left corner, `v` back from that wall and `z` up, its left corner standing at (x, y)."""

    x: float
    y: float

    def at(self, u: float, v: float, z: float = 0) -> Point:
        return self.x + (u + v) * METRE, self.y + (u - v) * METRE / 2 - z * METRE

    def spot(self, spot: Spot) -> Point:
        return self.at(*spot)


@dataclass(frozen=True)
class Face:
    """A wall of a block in metres: `s` along it from its left end, `z` up from the ground and `o`
    out of it towards the viewer. The lit wall runs along `u` from (u, v), the shaded one back
    along `v` from it."""

    frame: Frame
    u: float
    v: float
    lit: bool

    def at(self, s: float, z: float, o: float = 0) -> Point:
        if self.lit:
            return self.frame.at(self.u + s, self.v - o, z)
        return self.frame.at(self.u + o, self.v + s, z)

    def tone(self, colour: RGB, k: float = 1) -> RGB:
        """`colour` as it shows on this wall, `k` times as bright."""
        return shade(colour, k if self.lit else k * SHADED)

    def ground(self, s: float, o: float = 0) -> tuple[float, float]:
        """Where on the ground (u, v) a point `s` along the wall and `o` out of it stands."""
        if self.lit:
            return self.u + s, self.v - o
        return self.u + o, self.v + s

    def moved(self, o: float) -> Face:
        """The same wall moved `o` out towards the viewer."""
        return Face(self.frame, *self.ground(0, o), self.lit)

    def along(self) -> tuple[float, float]:
        """Which way on the ground the wall runs."""
        return (1.0, 0.0) if self.lit else (0.0, 1.0)

    def inward(self) -> tuple[float, float]:
        """Which way on the ground is straight in through the wall."""
        return (0.0, 1.0) if self.lit else (-1.0, 0.0)

    def jut(self, s0: float, s1: float, out: float) -> tuple[float, float, float, float]:
        """The ground, u0, u1, v0 and v1, of a block jutting `out` from the wall from `s0` to
        `s1` along it."""
        if self.lit:
            return self.u + s0, self.u + s1, self.v - out, self.v
        return self.u, self.u + out, self.v + s0, self.v + s1


def _hall(
    p: Painter,
    f: Frame,
    ground: tuple[float, float, float, float],
    z0: float,
    z1: float,
    wall: RGB,
    top: RGB | None = None,
) -> tuple[Face, Face]:
    """A block standing on `ground` (u0, u1, v0, v1) from `z0` up to `z1`, its lit and shaded
    walls."""
    u0, u1, v0, v1 = ground
    x, y = f.at((u0 + u1) / 2, (v0 + v1) / 2, z0)
    p.hall(x, y, (u1 - u0) * METRE, (v1 - v0) * METRE, (z1 - z0) * METRE, wall, top)
    return Face(f, u0, v0, True), Face(f, u1, v0, False)


def _pane(
    p: Painter,
    face: Face,
    s0: float,
    s1: float,
    z0: float,
    z1: float,
    colour: RGB,
    o: float = 0,
    k: float = 1,
) -> None:
    """A flat patch of `colour` on a wall from `s0` to `s1` along it and `z0` to `z1` up it."""
    a = face.at
    p.polygon([a(s0, z0, o), a(s1, z0, o), a(s1, z1, o), a(s0, z1, o)], face.tone(colour, k))


def _rod(
    p: Painter,
    face: Face,
    start: tuple[float, float],
    end: tuple[float, float],
    wide: float,
    colour: RGB,
    o: float = 0,
) -> None:
    """A bar `wide` metres thick on a wall from (s, z) `start` to `end`."""
    _bar(p, face.at(*start, o), face.at(*end, o), wide * METRE, face.tone(colour))


def _shadow(p: Painter, face: Face, s0: float, s1: float, z0: float, z1: float, k: float) -> None:
    """A shadow `k` deep cast over a wall from `s0` to `s1` along it and `z0` to `z1` up it."""
    a = face.at
    p.glaze([a(s0, z0), a(s1, z0), a(s1, z1), a(s0, z1)], (20, 18, 30), k)


def _ledge(
    p: Painter, face: Face, s0: float, s1: float, z: float, out: float, thick: float, colour: RGB
) -> None:
    """A slab jutting `out` from a wall from `s0` to `s1` along it, its top `z` up and `thick`
    deep, such as a sill, a string course or a cornice: lit on top, its end showing."""
    a = face.at
    p.polygon([a(s0, z), a(s1, z), a(s1, z, out), a(s0, z, out)], shade(colour, 1.08))
    p.polygon(
        [a(s0, z, out), a(s1, z, out), a(s1, z - thick, out), a(s0, z - thick, out)],
        face.tone(colour, 0.92),
    )
    end, k = (s1, SHADED * 0.9) if face.lit else (s0, 0.96)
    p.polygon(
        [a(end, z), a(end, z, out), a(end, z - thick, out), a(end, z - thick)], shade(colour, k)
    )


def _blooms(p: Painter, spots: list[Point], flower: RGB, rng: random.Random) -> None:
    """Leaves and flowers heaped over each of `spots`, as in a window box or a pot."""
    m = METRE
    for x, y in spots:
        p.blob(x - 0.2 * m, y - 0.16 * m, x + 0.2 * m, y + 0.14 * m, FOLIAGE)
    for x, y in spots:
        for _ in range(2):
            dx, dy = rng.uniform(-0.16, 0.16) * m, rng.uniform(-0.2, 0.06) * m
            r = 0.07 * m
            p.blob(x + dx - r, y + dy - r, x + dx + r, y + dy + r, flower)


def _casement(
    p: Painter,
    face: Face,
    s: float,
    z0: float,
    z1: float,
    wide: float,
    wall: RGB,
    trim: RGB = SILL,
    *,
    glass: RGB = WINDOW,
    bars: str = "cross",
    sill: RGB | None = SILL,
    shutters: RGB | None = None,
    surround: RGB | None = None,
    flowers: RGB | None = None,
    curtain: RGB | None = None,
    rng: random.Random | None = None,
) -> None:
    """A window `wide` across centred `s` along a wall, from `z0` to `z1` up it, set into the
    wall's depth: its reveal shows on one side, a painted frame holds the glass, with glazing
    bars (`bars`: cross, sash, transom or none) and the sky shining in its upper panes. A stone
    sill under it, and if given a plaster surround, folded-back shutters, curtains drawn back
    inside and a box of flowers."""
    s0, s1 = s - wide / 2, s + wide / 2
    if surround is not None:
        _pane(p, face, s0 - 0.16, s1 + 0.16, z0 - 0.1, z1 + 0.16, surround)
    if shutters is not None:
        leaf = wide / 2
        for a, b in ((s0 - leaf - 0.02, s0 - 0.02), (s1 + 0.02, s1 + leaf + 0.02)):
            _pane(p, face, a, b, z0, z1, shutters, 0.04)
            _pane(p, face, a + 0.07, b - 0.07, z0 + 0.08, z1 - 0.08, shutters, 0.04, 0.82)
            for z in (z0 + (z1 - z0) * 0.36, z0 + (z1 - z0) * 0.68):
                _rod(p, face, (a + 0.07, z), (b - 0.07, z), 0.06, shade(shutters, 1.18), 0.04)
    _pane(p, face, s0, s1, z0, z1, shade(wall, 0.56))
    f0, f1 = (s0 + 0.09, s1) if face.lit else (s0, s1 - 0.09)
    _pane(p, face, f0, f1, z0, z1 - 0.04, trim)
    g0, g1, h0, h1 = f0 + 0.08, f1 - 0.08, z0 + 0.08, z1 - 0.12
    _pane(p, face, g0, g1, h0, h1, glass)
    a = face.at
    sky = shade(glass, 1.55)
    p.polygon(
        [a(g0, h1), a(g0 + (g1 - g0) * 0.62, h1), a(g0, h1 - (h1 - h0) * 0.7)],
        face.tone(sky),
    )
    if curtain is not None:
        reach = (g1 - g0) * 0.2
        for edge, inner in ((g0, g0 + reach), (g1, g1 - reach)):
            p.polygon(
                [a(edge, h1), a(inner, h1), a(edge + (inner - edge) * 0.45, h0), a(edge, h0)],
                face.tone(curtain),
            )
    middle = (g0 + g1) / 2
    if bars == "cross":
        _rod(p, face, (middle, h0), (middle, h1), 0.07, trim)
        _rod(p, face, (g0, h0 + (h1 - h0) * 0.68), (g1, h0 + (h1 - h0) * 0.68), 0.07, trim)
    elif bars == "sash":
        meet = (h0 + h1) / 2
        _rod(p, face, (g0, meet), (g1, meet), 0.08, trim)
        _rod(p, face, (middle, h0), (middle, h1), 0.045, trim)
    elif bars == "transom":
        _rod(p, face, (g0, h0 + (h1 - h0) * 0.72), (g1, h0 + (h1 - h0) * 0.72), 0.07, trim)
        _rod(p, face, (middle, h0), (middle, h0 + (h1 - h0) * 0.72), 0.07, trim)
    if sill is not None:
        _ledge(p, face, s0 - 0.08, s1 + 0.08, z0 + 0.02, 0.14, 0.08, sill)
    if flowers is not None:
        box = shade(TERRACOTTA, 0.9)
        _pane(p, face, s0, s1, z0 - 0.3, z0 - 0.06, box, 0.2)
        _ledge(p, face, s0, s1, z0 - 0.06, 0.2, 0.05, box)
        count = max(3, round(wide / 0.24))
        spots = [face.at(s0 + (s1 - s0) * (k + 0.5) / count, z0 - 0.02, 0.12) for k in range(count)]
        _blooms(p, spots, flowers, rng or random.Random(round(s * 100)))


def _door(
    p: Painter,
    face: Face,
    s: float,
    wide: float,
    z0: float,
    tall: float,
    wall: RGB,
    leaf: RGB,
    trim: RGB = SILL,
    *,
    glazed: bool = False,
    fanlight: bool = False,
    planks: bool = False,
) -> None:
    """A front door `wide` across centred `s` along a wall, from `z0` up `tall`, in a painted
    frame set into the wall's depth: two panels, a glazed upper half or upright planks, a brass
    knob, and a half-round fanlight over it if `fanlight`."""
    s0, s1 = s - wide / 2, s + wide / 2
    top = z0 + tall
    if fanlight:
        arc = [
            face.at(s + wide / 2 * 1.1 * math.cos(t), top + wide * 0.5 * math.sin(t))
            for t in [math.pi * k / 10 for k in range(11)]
        ]
        p.polygon(arc, face.tone(trim))
        inner = [
            face.at(s + wide * 0.42 * math.cos(t), top + 0.04 + wide * 0.4 * math.sin(t))
            for t in [math.pi * k / 10 for k in range(11)]
        ]
        p.polygon(inner, face.tone(shade(WINDOW, 1.3)))
        for t in (math.pi / 4, math.pi / 2, 3 * math.pi / 4):
            _rod(
                p,
                face,
                (s, top + 0.04),
                (s + wide * 0.42 * math.cos(t), top + 0.04 + wide * 0.4 * math.sin(t)),
                0.04,
                trim,
            )
    _pane(p, face, s0 - 0.1, s1 + 0.1, z0, top + 0.1, trim)
    _pane(p, face, s0, s1, z0, top, shade(wall, 0.5))
    l0, l1 = (s0 + 0.1, s1) if face.lit else (s0, s1 - 0.1)
    _pane(p, face, l0, l1, z0, top - 0.02, leaf)
    if planks:
        for k in range(1, 6):
            sx = l0 + (l1 - l0) * k / 6
            _rod(p, face, (sx, z0 + 0.05), (sx, top - 0.06), 0.03, shade(leaf, 0.7))
        _rod(p, face, (l0 + 0.06, z0 + 0.5), (l1 - 0.06, top - 0.6), 0.07, shade(leaf, 0.82))
    else:
        mid = z0 + tall * 0.48
        _pane(p, face, l0 + 0.1, l1 - 0.1, z0 + 0.2, mid - 0.08, leaf, k=0.8)
        if glazed:
            _pane(p, face, l0 + 0.1, l1 - 0.1, mid + 0.08, top - 0.14, shade(WINDOW, 1.2))
            _rod(p, face, ((l0 + l1) / 2, mid + 0.08), ((l0 + l1) / 2, top - 0.14), 0.04, leaf)
        else:
            _pane(p, face, l0 + 0.1, l1 - 0.1, mid + 0.08, top - 0.16, leaf, k=0.8)
    knob = face.at(l1 - 0.14 if face.lit else l0 + 0.14, z0 + tall * 0.47)
    r = 0.06 * METRE
    p.blob(knob[0] - r, knob[1] - r, knob[0] + r, knob[1] + r, BRASS)


def _steps(
    p: Painter,
    f: Frame,
    face: Face,
    s0: float,
    s1: float,
    rise: float,
    depth: float,
    colour: RGB = STEP,
) -> None:
    """Stone steps before a wall from `s0` to `s1` along it, up `rise` to its door, `depth`
    out from it, one step for every 0.18 m."""
    count = max(1, round(rise / 0.18))
    for k in range(count):
        out = depth * (count - k) / count
        _hall(p, f, face.jut(s0, s1, out), 0, rise * (k + 1) / count, colour, shade(colour, 1.1))


@dataclass(frozen=True)
class Slope:
    """A plane of roof in metres. Its eave runs `length` along `along` from `origin`, and from
    there it climbs `inward`, `pitch` metres up for every metre in, up to its top edge: points
    (a, b), `a` along the eave and `b` in from it, from one end of the eave to the other."""

    origin: Spot
    along: tuple[float, float]
    inward: tuple[float, float]
    pitch: float
    length: float
    top: tuple[tuple[float, float], ...]

    def spot(self, a: float, b: float) -> Spot:
        u, v, z = self.origin
        return (
            u + a * self.along[0] + b * self.inward[0],
            v + a * self.along[1] + b * self.inward[1],
            z + b * self.pitch,
        )

    def height(self, u: float, v: float) -> float:
        """How high the plane stands over (u, v)."""
        u0, v0, z0 = self.origin
        return z0 + ((u - u0) * self.inward[0] + (v - v0) * self.inward[1]) * self.pitch

    def reach(self, a: float) -> float:
        """How far in from the eave the plane reaches `a` along it."""
        for (a0, b0), (a1, b1) in pairwise(self.top):
            if a0 <= a <= a1:
                return b0 + (b1 - b0) * (a - a0) / ((a1 - a0) or 1)
        return 0

    def span(self, b: float) -> tuple[float, float]:
        """From where to where along the eave the plane runs `b` in from it."""
        return _edge(self.top, b), _edge(tuple(reversed(self.top)), b)


def _edge(points: tuple[tuple[float, float], ...], b: float) -> float:
    """How far along the eave the top edge through `points` first reaches `b` in from it,
    walking from its first point."""
    first, deep = points[0]
    if b <= deep:
        return first
    for (a0, b0), (a1, b1) in pairwise(points):
        if b0 < b <= b1:
            return a0 + (a1 - a0) * (b - b0) / (b1 - b0)
    return first


def _tiles_on(
    p: Painter, f: Frame, slope: Slope, colour: RGB, cover: str, rng: random.Random
) -> None:
    """The courses of a roof's covering on a plane of it: rolls of pantiles, courses of plain
    tiles or slates, or the standing seams of sheet metal, each slate or tile a touch lighter or
    darker than the next, as weathering leaves them."""
    across = math.hypot(1, slope.pitch)
    deepest = max(b for _, b in slope.top)
    course = {"pantile": 0.42, "plain": 0.26, "slate": 0.3}.get(cover)
    if course is not None:
        step = course / across
        width = {"pantile": 0.36, "plain": 0.3, "slate": 0.42}[cover]
        spread = {"pantile": 0.06, "plain": 0.08, "slate": 0.07}[cover]
        rows = int(deepest / step)
        for row in range(rows):
            b0, b1 = row * step, (row + 1) * step
            lo, hi = slope.span(b1)
            a = lo + (row % 2) * width / 2
            while a + width <= hi:
                if rng.random() < 0.45:
                    tint = shade(colour, 1 + rng.uniform(-spread, spread))
                    corners = [(a, b0), (a + width, b0), (a + width, b1), (a, b1)]
                    p.polygon([f.spot(slope.spot(*c)) for c in corners], tint)
                a += width
        for row in range(1, rows + 1):
            b = row * step
            lo, hi = slope.span(b)
            if hi - lo > 0.1:
                _bar(
                    p,
                    f.spot(slope.spot(lo, b)),
                    f.spot(slope.spot(hi, b)),
                    0.05 * METRE,
                    shade(colour, 0.7),
                )
    roll = {"pantile": 0.36, "seam": 0.52}.get(cover)
    if roll is not None:
        a = roll / 2
        while a < slope.length:
            reach = slope.reach(a)
            if reach > 0.1:
                foot, head = slope.spot(a, 0.02), slope.spot(a, reach - 0.02)
                lit = shade(colour, 1.22 if cover == "seam" else 1.12)
                _bar(p, f.spot(foot), f.spot(head), 0.06 * METRE, lit)
                beside = slope.spot(a + 0.07, 0.02), slope.spot(a + 0.07, reach - 0.02)
                _bar(p, f.spot(beside[0]), f.spot(beside[1]), 0.05 * METRE, shade(colour, 0.8))
            a += roll


def _roof_plane(
    p: Painter, f: Frame, slope: Slope, colour: RGB, cover: str, rng: random.Random
) -> None:
    """A plane of roof in `colour` with its covering on it."""
    outline = [slope.spot(0, 0), slope.spot(slope.length, 0)]
    outline += [slope.spot(a, b) for a, b in reversed(slope.top)]
    p.polygon([f.spot(s) for s in outline], colour, shade(colour, 0.6))
    _tiles_on(p, f, slope, colour, cover, rng)


def _strip(p: Painter, f: Frame, slope: Slope, a0: float, a1: float, colour: RGB) -> None:
    """The part of a plane of roof from `a0` to `a1` along its eave, such as the verge that
    overhangs a gable in front of it."""
    corners = [(a0, 0.0), (a1, 0.0), (a1, slope.reach(a1)), (a0, slope.reach(a0))]
    p.polygon([f.spot(slope.spot(a, b)) for a, b in corners], colour)


def _caps(p: Painter, f: Frame, slope: Slope, colour: RGB) -> None:
    """Rounded capping tiles along a plane's ridge and hips, lit along their crown, with the
    shadow they cast on the plane under them."""
    for (a0, b0), (a1, b1) in pairwise(slope.top):
        start, end = f.spot(slope.spot(a0, b0)), f.spot(slope.spot(a1, b1))
        under = f.spot(slope.spot(a0, b0 - 0.22)), f.spot(slope.spot(a1, b1 - 0.22))
        _bar(p, under[0], under[1], 0.08 * METRE, shade(colour, 0.58))
        _bar(p, start, end, 0.34 * METRE, shade(colour, 0.92))
        crown = (start[0], start[1] - 0.05), (end[0], end[1] - 0.05)
        _bar(p, crown[0], crown[1], 0.12 * METRE, shade(colour, 1.32))


def _band(p: Painter, f: Frame, spots: list[Spot], thick: float, colour: RGB) -> None:
    """A board `thick` deep hanging under the line through `spots`: a fascia or a bargeboard."""
    for (u0, v0, z0), (u1, v1, z1) in pairwise(spots):
        p.polygon(
            [
                f.at(u0, v0, z0),
                f.at(u1, v1, z1),
                f.at(u1, v1, z1 - thick),
                f.at(u0, v0, z0 - thick),
            ],
            colour,
        )


def _gutter(p: Painter, f: Frame, slope: Slope, fascia: RGB, tone: float) -> None:
    """The fascia board along a plane's eave and a zinc gutter hung on it."""
    ends = [slope.spot(0, 0), slope.spot(slope.length, 0)]
    _band(p, f, ends, 0.2, shade(fascia, tone))
    ou, ov = -slope.inward[0] * 0.1, -slope.inward[1] * 0.1
    a, b = ((u + ou, v + ov, z - 0.14) for u, v, z in ends)
    _bar(p, f.spot(a), f.spot(b), 0.17 * METRE, shade(GUTTER, tone))
    _bar(
        p,
        f.at(a[0], a[1], a[2] + 0.06),
        f.at(b[0], b[1], b[2] + 0.06),
        0.05 * METRE,
        shade(GUTTER, tone * 1.35),
    )


def _downpipe(p: Painter, face: Face, s: float, eave: float, out: float) -> None:
    """A zinc downpipe from the gutter `out` from a wall down it at `s` along it to a shoe."""
    _bar(
        p,
        face.at(s, eave - 0.05, out),
        face.at(s, eave - 0.45, 0.06),
        0.1 * METRE,
        face.tone(GUTTER),
    )
    _rod(p, face, (s, eave - 0.45), (s, 0.25), 0.1, GUTTER, 0.06)
    _rod(p, face, (s, 0.3), (s + (0.2 if face.lit else -0.2), 0.1), 0.1, GUTTER, 0.1)
    for z in (1.2, 2.6, 4.0):
        if z < eave - 0.5:
            _rod(p, face, (s - 0.07, z), (s + 0.07, z), 0.06, shade(GUTTER, 0.7), 0.07)


@dataclass(frozen=True)
class Roof:
    """The planes of a roof, which stand over (u, v) at the lowest of their heights."""

    planes: tuple[Slope, ...]

    def height(self, u: float, v: float) -> float:
        return min(plane.height(u, v) for plane in self.planes)


def _stack(
    p: Painter,
    f: Frame,
    roof: Roof,
    ground: tuple[float, float, float, float],
    top: float,
    colour: RGB,
    *,
    pots: int = 0,
    cap: RGB | None = None,
    courses: bool = True,
) -> None:
    """A chimney stack standing up through a roof on `ground` (u0, u1, v0, v1) to `top`, its
    foot cut by the roof's planes: brick courses, a corbelled band near its top, and clay pots
    on it, or a slab cap of `cap` on a plastered one."""
    u0, u1, v0, v1 = ground
    lit = [f.at(u0, v0, top), f.at(u1, v0, top)]
    lit += [f.at(u, v0, roof.height(u, v0)) for u in (u1, (u0 + u1) / 2, u0)]
    p.polygon(lit, colour, shade(colour, 0.6))
    side = [f.at(u1, v0, top), f.at(u1, v1, top)]
    side += [
        f.at(u1, v1 - (v1 - v0) * k / 6, roof.height(u1, v1 - (v1 - v0) * k / 6)) for k in range(7)
    ]
    p.polygon(side, shade(colour, SHADED), shade(colour, 0.5))
    if courses:
        z = top - 0.5
        while z > roof.height(u0, v0) + 0.1:
            _bar(p, f.at(u0, v0, z), f.at(u1, v0, z), 0.04 * METRE, shade(colour, 0.8))
            _bar(p, f.at(u1, v0, z), f.at(u1, v1, z), 0.04 * METRE, shade(colour, 0.62))
            z -= 0.3
    band = (u0 - 0.07, u1 + 0.07, v0 - 0.07, v1 + 0.07)
    if cap is None:
        _hall(p, f, band, top - 0.32, top - 0.12, shade(colour, 0.92), shade(colour, 0.8))
        _hall(p, f, ground, top - 0.12, top, colour, shade(colour, 0.5))
    else:
        _hall(
            p,
            f,
            (u0 - 0.12, u1 + 0.12, v0 - 0.12, v1 + 0.12),
            top,
            top + 0.12,
            cap,
            shade(cap, 1.1),
        )
    for k in range(pots):
        u = u0 + (u1 - u0) * (k + 0.5) / pots
        v = (v0 + v1) / 2
        _hall(
            p,
            f,
            (u - 0.11, u + 0.11, v - 0.11, v + 0.11),
            top,
            top + 0.38,
            TERRACOTTA,
            (52, 40, 36),
        )


SIDE = 6 / METRE
WALL_HIGH = 4 / METRE
ROOF_RISE = 4 / METRE
EAVE = 0.35
VERGE = 0.3
# How far the rafters lift a house's roof over the tops of the walls it stands on, and how
# steeply it climbs from there to its ridge.
LIFT = 0.25
PITCH = (ROOF_RISE - LIFT) / (SIDE / 2)


@dataclass(frozen=True)
class HouseLook:
    """How one of the houses is built: the facing of its walls (plaster, brick, timber framing,
    boards, stone, or a chalet's plaster under boards), the form of its roof (a gable along its
    lit wall, a gable to the front, hipped, half-hipped or a stepped gable to the front) and what
    covers it, the paint of its frames and door, whether it stands two storeys or on a raised
    floor with low windows under its eaves, where its windows and door are, a porch, dormers,
    chimneys, and the things that stand about its garden: each a name and where it stands."""

    facing: str = "plaster"
    roof: str = "gable"
    cover: str = "pantile"
    trim: RGB = SILL
    door: RGB = DOOR
    door_style: str = "panel"
    bars: str = "cross"
    shutters: RGB | None = None
    surround: RGB | None = None
    storeys: str = "two"
    axes: tuple[float, ...] = (1.5, 4.0, 6.5)
    door_at: float = 4.0
    side_door: bool = False
    porch: str = ""
    dormers: tuple[float, ...] = ()
    shed_dormer: bool = False
    loft: bool = True
    chimneys: tuple[tuple[float, float], ...] = ((5.4, 4.0),)
    stack: str = "pots"
    garden: tuple[tuple[str | float, ...], ...] = ()
    flowers: RGB | None = None
    dressing: RGB = PLINTH
    board: RGB | None = None
    quoins: bool = False
    bands: RGB | None = None
    ladder: bool = False
    lamp: bool = False


type Extent = tuple[float, float]


@dataclass(frozen=True)
class Wall:
    """A stretch of wall to face: a rectangle `width` across up to `base`, or with `apex` the
    triangle of a gable from `base` up to it."""

    face: Face
    width: float
    base: float
    apex: float | None = None
    steps: int = 0

    def tread(self) -> float:
        """How long each step of a stepped gable is."""
        return self.width / 2 / (self.steps + 0.5)

    def step(self, i: int) -> float:
        """How high the `i`th step of a stepped gable stands, from its foot: a little over the
        roof behind it."""
        rise = (self.apex or self.base) - self.base
        return self.base + rise * (i + 1) * self.tread() / (self.width / 2) + 0.35

    def extent(self, z: float) -> Extent:
        """From where to where along the wall it runs `z` up."""
        if self.apex is None or z <= self.base:
            return 0.0, self.width
        if self.steps:
            for i in range(self.steps):
                if z <= self.step(i):
                    return i * self.tread(), self.width - i * self.tread()
            inset = self.steps * self.tread()
            return inset, self.width - inset
        inset = self.width / 2 * (z - self.base) / (self.apex - self.base)
        return inset, self.width - inset

    def top(self, s: float) -> float:
        """How high the wall rises `s` along it."""
        if self.apex is None:
            return self.base
        half = self.width / 2
        return self.base + (self.apex - self.base) * (1 - abs(s - half) / half)


def _brickwork(
    p: Painter, wall: Wall, z0: float, z1: float, brick: RGB, rng: random.Random
) -> None:
    """Courses of bricks over a wall from `z0` up to `z1`: a scatter of bricks a shade lighter or
    darker than the rest, and a mortar line every fourth course."""
    course, z, row = 0.075, z0, 0
    while z + course <= z1:
        s0, s1 = wall.extent(z + course)
        s = s0 + (0.13 if row % 2 else 0)
        while s + 0.25 <= s1:
            if rng.random() < 0.2:
                tint = shade(brick, rng.choice((0.84, 0.9, 1.08, 1.14)))
                _pane(p, wall.face, s, s + 0.25, z + 0.01, z + course - 0.01, tint)
            s += 0.26
        if row % 4 == 3 and s1 - s0 > 0.2:
            _rod(p, wall.face, (s0, z + course), (s1, z + course), 0.03, shade(brick, 0.8))
        z += course
        row += 1


def _rubble(p: Painter, wall: Wall, z0: float, z1: float, rng: random.Random) -> None:
    """Rough fieldstones laid in courses over a wall from `z0` up to `z1`, each its own shade,
    with the mortar showing between them."""
    z = z0
    while z < z1 - 0.1:
        high = min(rng.uniform(0.26, 0.4), z1 - z)
        lo, hi = wall.extent(z + high)
        s = lo - rng.uniform(0, 0.3)
        while s < hi:
            long = rng.uniform(0.32, 0.7)
            a, b = max(s, lo) + 0.035, min(s + long, hi) - 0.035
            if b - a > 0.08:
                tint = shade(FIELDSTONE, rng.uniform(0.82, 1.14))
                _pane(p, wall.face, a, b, z + 0.035, z + high - 0.03, tint)
            s += long
        z += high


def _boarding(
    p: Painter, wall: Wall, z0: float, z1: float, colour: RGB, rng: random.Random
) -> None:
    """Overlapping weatherboards over a wall from `z0` up to `z1`, each casting a thin shadow
    on the one under it."""
    z = z0 + 0.27
    while z < z1:
        s0, s1 = wall.extent(z)
        _rod(p, wall.face, (s0, z), (s1, z), 0.05, shade(colour, 0.66))
        _rod(p, wall.face, (s0, z - 0.06), (s1, z - 0.06), 0.03, shade(colour, 1.12))
        z += 0.27
    for _ in range(int(wall.width * 1.5)):
        s, zz = (
            rng.uniform(0.3, wall.width - 0.6),
            z0 + 0.27 * rng.randint(0, int((z1 - z0) / 0.27) - 1),
        )
        lo, hi = wall.extent(zz + 0.27)
        if lo < s < hi - 0.6:
            _pane(p, wall.face, s, s + 0.6, zz + 0.03, zz + 0.2, colour, k=rng.choice((0.94, 1.05)))


def _battens(p: Painter, wall: Wall, z0: float, colour: RGB) -> None:
    """Upright boards with battens over their joints over a wall from `z0` up to its top."""
    s = 0.2
    while s < wall.width - 0.05:
        _rod(p, wall.face, (s, z0), (s, wall.top(s) - 0.05), 0.05, shade(colour, 0.7))
        s += 0.22


def _framing(p: Painter, wall: Wall, plan: HouseLook, floor: float) -> None:
    """The oak timber frame of a half-timbered wall: a sill on the plinth, a beam under each
    floor and a plate under the eaves, posts at its corners and beside every window, rails
    under and over them, and braces running up from its corners."""
    face, beam = wall.face, 0.17
    long = wall.width
    for z in (floor + 0.1, 2.95, wall.base - 0.1):
        _rod(p, face, (0, z), (long, z), beam, OAK)
    posts = [0.1, long - 0.1]
    axes = plan.axes if face.lit else (2.3, 5.7)
    for s in axes:
        posts += [s - 0.62, s + 0.62]
    for s in posts:
        for z0, z1 in ((floor + 0.1, 2.95), (2.95, wall.base - 0.1)):
            _rod(p, face, (s, z0), (s, z1), beam, OAK)
    for s in axes:
        _rod(p, face, (s - 0.62, 0.92), (s + 0.62, 0.92), beam * 0.8, OAK)
        _rod(p, face, (s - 0.62, 3.1), (s + 0.62, 3.1), beam * 0.8, OAK)
    bays = sorted(posts)
    for (a, b), z0, z1 in (
        ((bays[0], bays[1]), floor + 0.1, 2.95),
        ((bays[-2], bays[-1]), floor + 0.1, 2.95),
        ((bays[0], bays[1]), 2.95, wall.base - 0.1),
        ((bays[-2], bays[-1]), 2.95, wall.base - 0.1),
    ):
        if b - a > 0.4:
            start, end = ((a, z0), (b, z1)) if a < long / 2 else ((b, z0), (a, z1))
            _rod(p, face, start, end, beam, OAK)


def _gable_framing(p: Painter, wall: Wall) -> None:
    """The timbers of a half-timbered gable: a collar beam, a king post to the ridge and braces
    from its foot to the rafters."""
    face, half = wall.face, wall.width / 2
    apex = wall.apex or wall.base
    _rod(p, face, (0.3, wall.base + 0.1), (wall.width - 0.3, wall.base + 0.1), 0.17, OAK)
    collar = wall.base + (apex - wall.base) * 0.48
    lo, hi = wall.extent(collar)
    _rod(p, face, (lo, collar), (hi, collar), 0.16, OAK)
    _rod(p, face, (half, wall.base + 0.1), (half, apex - 0.2), 0.17, OAK)
    for s in (half - 1.9, half + 1.9):
        _rod(p, face, (half, wall.base + 0.9), (s, wall.base + 0.2), 0.14, OAK)
        _rod(p, face, (s, wall.base + 0.1), (s, wall.top(s) - 0.1), 0.15, OAK)


def _quoins(p: Painter, face: Face, length: float, z0: float, z1: float, colour: RGB) -> None:
    """Dressed stones up a wall's two corners, long and short in turn."""
    z, k = z0, 0
    while z + 0.4 <= z1:
        wide = 0.56 if k % 2 == 0 else 0.34
        _pane(p, face, 0, wide, z + 0.03, z + 0.39, colour)
        _pane(p, face, length - wide, length, z + 0.03, z + 0.39, colour)
        z, k = z + 0.42, k + 1


def _face_wall(
    p: Painter, wall: Wall, plan: HouseLook, colour: RGB, z0: float, rng: random.Random
) -> None:
    """Lays a house's facing over a stretch of its wall from `z0` up."""
    top = wall.apex if wall.apex is not None else wall.base
    if plan.facing == "brick":
        _brickwork(p, wall, z0, top, colour, rng)
    elif plan.facing == "stone":
        _rubble(p, wall, z0, top, rng)
    elif plan.facing == "boards":
        _boarding(p, wall, z0, top, colour, rng)
    elif plan.facing == "chalet":
        timber = (150, 98, 58)
        if wall.apex is None:
            _pane(p, wall.face, 0, wall.width, 2.9, wall.base, timber)
            _battens(p, Wall(wall.face, wall.width, wall.base), 2.9, timber)
            _ledge(p, wall.face, 0, wall.width, 2.95, 0.1, 0.14, shade(timber, 0.8))
        else:
            p.polygon(
                [
                    wall.face.at(0, wall.base),
                    wall.face.at(wall.width, wall.base),
                    wall.face.at(wall.width / 2, top),
                ],
                wall.face.tone(timber),
            )
            _battens(p, wall, wall.base, timber)
    elif plan.facing == "timber":
        if wall.apex is None:
            _framing(p, wall, plan, z0)
        else:
            _gable_framing(p, wall)


def _gable_slopes(
    high: float, rise: float, eave: float, verge: float, lift: float
) -> tuple[Slope, Slope]:
    """The front and back planes of a gable roof whose ridge runs along a block's lit wall."""
    k = (rise - lift) / (SIDE / 2)
    ze = high + lift - eave * k
    run, deep = SIDE + 2 * verge, SIDE / 2 + eave
    front = Slope((-verge, -eave, ze), (1, 0), (0, 1), k, run, ((0, deep), (run, deep)))
    back = Slope(
        (SIDE + verge, SIDE + eave, ze), (-1, 0), (0, -1), k, run, ((0, deep), (run, deep))
    )
    return front, back


def _hip_slopes(
    high: float, rise: float, eave: float, inset: float, lift: float
) -> tuple[Slope, Slope, Slope, Slope]:
    """The front, back, right and left planes of a hipped roof over a block: a ridge along its
    lit wall ending `inset` in from either end, and steeper hips down to its ends."""
    k = (rise - lift) / (SIDE / 2)
    end_pitch = (rise - lift) / inset
    g = eave * k / end_pitch
    ze = high + lift - eave * k
    run, deep, wide = SIDE + 2 * g, SIDE / 2 + eave, SIDE + 2 * eave
    hips = ((0.0, 0.0), (inset + g, deep), (run - inset - g, deep), (run, 0.0))
    ends = ((0.0, 0.0), (deep, inset + g), (wide, 0.0))
    return (
        Slope((-g, -eave, ze), (1, 0), (0, 1), k, run, hips),
        Slope((SIDE + g, SIDE + eave, ze), (-1, 0), (0, -1), k, run, hips),
        Slope((SIDE + g, -eave, ze), (0, 1), (-1, 0), end_pitch, wide, ends),
        Slope((-g, SIDE + eave, ze), (0, -1), (1, 0), end_pitch, wide, ends),
    )


def _verge_shadow(p: Painter, wall: Wall, upto: float | None = None) -> None:
    """The shadow the verge of a roof casts down the two slanting edges of a gable."""
    a, half = wall.face.at, wall.width / 2
    apex = wall.apex or wall.base
    if upto is None:
        outer = [a(0, wall.base), a(half, apex), a(wall.width, wall.base)]
        inner = [a(wall.width - 0.5, wall.base), a(half, apex - 0.6), a(0.5, wall.base)]
    else:
        lo, hi = wall.extent(upto)
        outer = [a(0, wall.base), a(lo, upto), a(hi, upto), a(wall.width, wall.base)]
        inner = [a(wall.width - 0.5, wall.base), a(hi - 0.4, upto - 0.3), a(lo + 0.4, upto - 0.3)]
        inner.append(a(0.5, wall.base))
    p.glaze(outer + inner, (20, 18, 30), 0.24)


def _gable_window(p: Painter, face: Face, plan: HouseLook, wall: RGB, front: bool) -> None:
    """The windows of the loft in a gable: a pair to the front, one to the side."""
    if front:
        for s in (3.3, 4.7):
            _casement(p, face, s, 6.15, 7.15, 0.68, wall, plan.trim, bars=plan.bars)
    else:
        _casement(p, face, SIDE / 2, 6.3, 7.25, 0.72, wall, plan.trim, bars=plan.bars)


def _gable_roof(
    p: Painter, f: Frame, plan: HouseLook, wall: RGB, roof: RGB, rng: random.Random
) -> Roof:
    """A gable roof whose ridge runs along the lit wall, its gable on the shaded wall, with
    overhanging eaves and verges, a fascia and gutter along its eave and bargeboards up its
    verge."""
    e, g = EAVE, VERGE
    front, back = _gable_slopes(WALL_HIGH, ROOF_RISE, e, g, LIFT)
    ze, zt = front.origin[2], WALL_HIGH + ROOF_RISE
    end = Face(f, SIDE, 0, False)
    gable = Wall(end, SIDE, WALL_HIGH, zt)
    _roof_plane(p, f, back, shade(roof, 0.62), plan.cover, rng)
    p.polygon(
        [end.at(0, WALL_HIGH - 0.1), end.at(SIDE, WALL_HIGH - 0.1), end.at(SIDE / 2, zt)],
        end.tone(wall),
    )
    _face_wall(p, gable, plan, wall, WALL_HIGH, rng)
    if plan.loft:
        _gable_window(p, end, plan, wall, False)
    _verge_shadow(p, gable)
    _strip(p, f, back, 0, g, shade(roof, 0.62))
    _roof_plane(p, f, front, roof, plan.cover, rng)
    _caps(p, f, front, roof)
    board = plan.board or shade(roof, 0.5)
    verge = [(SIDE + g, -e, ze), (SIDE + g, SIDE / 2, zt), (SIDE + g, SIDE + e, ze)]
    _band(p, f, verge, 0.22, shade(board, SHADED))
    _gutter(p, f, front, board, 1)
    return Roof((front, back))


def _front_roof(
    p: Painter, f: Frame, plan: HouseLook, wall: RGB, roof: RGB, rng: random.Random
) -> Roof:
    """A gable roof whose ridge runs back from the lit wall, so the lit wall rises into the
    gable, with bargeboards up its verge, or a stepped gable of brick standing over the roof
    with stone coping on its steps."""
    k = PITCH
    stepped = plan.roof == "stepped"
    e, g = EAVE, 0.0 if stepped else VERGE
    ze, zt = WALL_HIGH + LIFT - e * k, WALL_HIGH + ROOF_RISE
    run, deep = SIDE + 2 * g, SIDE / 2 + e
    right = Slope((SIDE + e, -g, ze), (0, 1), (-1, 0), k, run, ((0, deep), (run, deep)))
    left = Slope((-e, SIDE + g, ze), (0, -1), (1, 0), k, run, ((0, deep), (run, deep)))
    face = Face(f, 0, 0, True)
    board = plan.board or shade(roof, 0.5)
    _roof_plane(p, f, left, shade(roof, 0.84), plan.cover, rng)
    if stepped:
        _roof_plane(p, f, right, shade(roof, SHADED), plan.cover, rng)
        _caps(p, f, right, shade(roof, SHADED))
        _gutter(p, f, right, board, SHADED)
        _stepped_gable(p, face, plan, wall, rng)
        return Roof((right, left))
    gable = Wall(face, SIDE, WALL_HIGH, zt)
    p.polygon(
        [face.at(0, WALL_HIGH - 0.1), face.at(SIDE, WALL_HIGH - 0.1), face.at(SIDE / 2, zt)], wall
    )
    _face_wall(p, gable, plan, wall, WALL_HIGH, rng)
    _gable_window(p, face, plan, wall, True)
    _verge_shadow(p, gable)
    _strip(p, f, left, run - g, run, shade(roof, 0.84))
    _roof_plane(p, f, right, shade(roof, SHADED), plan.cover, rng)
    _caps(p, f, right, shade(roof, SHADED))
    _band(p, f, [(-e, -g, ze), (SIDE / 2, -g, zt), (SIDE + e, -g, ze)], 0.24, board)
    if plan.facing in ("chalet", "brick"):
        tip = face.at(SIDE / 2, zt + 0.1, g + 0.05)
        _bar(p, tip, (tip[0], tip[1] - 0.9 * METRE), 0.12 * METRE, board)
        p.blob(
            tip[0] - 0.1 * METRE,
            tip[1] - 1.1 * METRE,
            tip[0] + 0.1 * METRE,
            tip[1] - 0.85 * METRE,
            board,
        )
    _gutter(p, f, right, board, SHADED)
    return Roof((right, left))


def _stepped_gable(p: Painter, face: Face, plan: HouseLook, wall: RGB, rng: random.Random) -> None:
    """A crow-stepped brick gable rising over the roof behind it, each step capped with stone,
    with iron wall anchors, loft windows and a hoist beam under its top."""
    zt = WALL_HIGH + ROOF_RISE
    gable = Wall(face, SIDE, WALL_HIGH, zt, steps=4)
    tread, top = gable.tread(), zt + 0.75
    outline = [(0.0, WALL_HIGH)]
    for i in range(gable.steps):
        outline += [(i * tread, gable.step(i)), ((i + 1) * tread, gable.step(i))]
    outline += [(gable.steps * tread, top), (SIDE - gable.steps * tread, top)]
    for i in reversed(range(gable.steps)):
        outline += [(SIDE - (i + 1) * tread, gable.step(i)), (SIDE - i * tread, gable.step(i))]
    outline.append((SIDE, WALL_HIGH))
    for i in range(gable.steps):
        s = SIDE - i * tread
        low = gable.step(i - 1) if i else WALL_HIGH + 0.2
        a = face.at
        p.polygon(
            [a(s, low), a(s, gable.step(i)), a(s, gable.step(i), -0.4), a(s, low, -0.4)],
            shade(wall, SHADED),
        )
    p.polygon([face.at(s, z) for s, z in outline], wall)
    _brickwork(p, Wall(face, SIDE, WALL_HIGH, top, steps=gable.steps), WALL_HIGH, top, wall, rng)
    for i in range(gable.steps):
        z = gable.step(i)
        for s0 in (i * tread, SIDE - (i + 1) * tread):
            _ledge(p, face, s0 - 0.06, s0 + tread + 0.06, z + 0.1, 0.08, 0.14, STEP)
    _ledge(
        p,
        face,
        gable.steps * tread - 0.06,
        SIDE - gable.steps * tread + 0.06,
        top + 0.1,
        0.08,
        0.14,
        STEP,
    )
    for s in (2.9, 5.1):
        _casement(p, face, s, 6.0, 6.95, 0.7, wall, plan.trim, bars="sash")
    _door(p, face, SIDE / 2, 0.8, 7.75, 1.05, wall, plan.door, plan.trim, planks=True)
    _bar(p, face.at(SIDE / 2, 9.2), face.at(SIDE / 2, 9.2, 0.9), 0.18 * METRE, OAK)
    hook = face.at(SIDE / 2, 9.1, 0.85)
    _bar(p, hook, (hook[0], hook[1] + 0.5 * METRE), 0.04 * METRE, (40, 40, 44))
    for s, z in ((1.0, 5.9), (7.0, 5.9), (2.2, 7.4), (5.8, 7.4), (4.0, 9.9)):
        _rod(p, face, (s - 0.18, z), (s + 0.18, z), 0.07, (44, 40, 40), 0.03)
        _rod(p, face, (s, z - 0.16), (s, z + 0.16), 0.05, (44, 40, 40), 0.03)


def _hip_roof(
    p: Painter, f: Frame, plan: HouseLook, wall: RGB, roof: RGB, rng: random.Random
) -> Roof:
    """A hipped roof: a short ridge along the lit wall and steeper hips down to both ends, with
    gutters all round."""
    front, back, right, left = _hip_slopes(WALL_HIGH, ROOF_RISE, EAVE, 2.4, LIFT)
    _roof_plane(p, f, back, shade(roof, 0.62), plan.cover, rng)
    _roof_plane(p, f, left, shade(roof, 0.8), plan.cover, rng)
    _roof_plane(p, f, front, roof, plan.cover, rng)
    _roof_plane(p, f, right, shade(roof, SHADED), plan.cover, rng)
    _caps(p, f, front, roof)
    board = plan.board or shade(roof, 0.5)
    _gutter(p, f, right, board, SHADED)
    _gutter(p, f, front, board, 1)
    return Roof((front, back, right, left))


def _half_hip_roof(
    p: Painter, f: Frame, plan: HouseLook, wall: RGB, roof: RGB, rng: random.Random
) -> Roof:
    """A half-hipped roof: a gable on the shaded wall cut off two thirds of the way up by a
    small hip down from the ridge."""
    k = PITCH
    e, g, inset = EAVE, VERGE, 1.4
    ze, zt = WALL_HIGH + LIFT - e * k, WALL_HIGH + ROOF_RISE
    zc = WALL_HIGH + ROOF_RISE * 0.6
    run, deep = SIDE + 2 * g, SIDE / 2 + e
    bc = (zc - ze) / k
    vc = bc - e
    hip_pitch = (zt - zc) / (g + inset)
    top = ((0, bc), (g + inset, deep), (run - g - inset, deep), (run, bc))
    front = Slope((-g, -e, ze), (1, 0), (0, 1), k, run, top)
    back = Slope((SIDE + g, SIDE + e, ze), (-1, 0), (0, -1), k, run, top)
    cut = SIDE - 2 * vc
    hip = Slope(
        (SIDE + g, vc, zc),
        (0, 1),
        (-1, 0),
        hip_pitch,
        cut,
        ((0, 0), (cut / 2, g + inset), (cut, 0)),
    )
    end = Face(f, SIDE, 0, False)
    zw = zc + hip_pitch * g
    vw = (zw - WALL_HIGH) / k
    a = end.at
    _roof_plane(p, f, back, shade(roof, 0.62), plan.cover, rng)
    p.polygon(
        [a(0, WALL_HIGH - 0.1), a(vw, zw), a(SIDE - vw, zw), a(SIDE, WALL_HIGH - 0.1)],
        end.tone(wall),
    )
    gable = Wall(end, SIDE, WALL_HIGH, zt)
    _face_wall(p, gable, plan, wall, WALL_HIGH, rng)
    _gable_window(p, end, plan, wall, False)
    _verge_shadow(p, gable, zw)
    _strip(p, f, back, 0, g, shade(roof, 0.62))
    _roof_plane(p, f, front, roof, plan.cover, rng)
    _roof_plane(p, f, hip, shade(roof, SHADED), plan.cover, rng)
    _caps(p, f, front, roof)
    board = plan.board or shade(roof, 0.5)
    for verge in (
        [(SIDE + g, -e, ze), (SIDE + g, vc, zc)],
        [(SIDE + g, SIDE - vc, zc), (SIDE + g, SIDE + e, ze)],
    ):
        _band(p, f, verge, 0.22, shade(board, SHADED))
    _band(p, f, [(SIDE + g, vc, zc), (SIDE + g, SIDE - vc, zc)], 0.16, shade(board, SHADED))
    _gutter(p, f, front, board, 1)
    return Roof((front, back, hip))


ROOFS_BY_FORM = {
    "gable": _gable_roof,
    "front": _front_roof,
    "stepped": _front_roof,
    "hip": _hip_roof,
    "half_hip": _half_hip_roof,
}


def _dormer(
    p: Painter,
    f: Frame,
    plane: Slope,
    face: Face,
    s: float,
    look: HouseLook,
    wall: RGB,
    tiles: RGB,
    rng: random.Random,
    inward: float = 0.55,
) -> None:
    """A dormer standing on a plane of roof over the wall `face`, centred `s` along it with its
    front `inward` in from the wall: a little gable of its own over a window, or with
    `look.shed_dormer` a wide dormer of two windows under a roof sloping gently back into the
    main one."""
    k = plane.pitch
    front = -inward
    base = plane.height(*face.ground(s, front))
    wide = 2.7 if look.shed_dormer else 1.5
    top, over = base + 1.3, 0.16
    lo, hi = s - wide / 2, s + wide / 2
    near = hi if face.lit else lo
    wall_face = face.moved(front)
    cheek_tone = SHADED if face.lit else 1.0
    board = look.board or shade(tiles, 0.5)
    a = face.at

    def meet(z: float) -> float:
        return front - (z - base) / k

    if look.shed_dormer:
        _pane(p, wall_face, lo, hi, base - 0.3, top, wall)
        for x in (s - wide * 0.23, s + wide * 0.23):
            _casement(p, wall_face, x, base + 0.1, top - 0.2, 0.82, wall, look.trim, bars=look.bars)
        lean, eave = 0.25, top + 0.08
        reach = (eave - base + k * over) / (k - lean)
        back = front + over - reach
        p.polygon(
            [
                a(near, base - 0.3, front),
                a(near, eave, front),
                a(near, eave + lean * reach - 0.05, back),
            ],
            shade(wall, cheek_tone),
        )
        u, v = face.ground(lo - over, front + over)
        shed = Slope(
            (u, v, eave),
            face.along(),
            face.inward(),
            lean,
            wide + 2 * over,
            ((0.0, reach), (wide + 2 * over, reach)),
        )
        _roof_plane(p, f, shed, shade(tiles, 1.06), look.cover, rng)
        _band(p, f, [shed.spot(0, 0), shed.spot(wide + 2 * over, 0)], 0.16, board)
        return
    pitch = 1.1
    ze = top - 0.1
    zr = ze + (wide / 2 + over) * pitch
    eave_back, ridge_back = front + over - meet(ze), front + over - meet(zr)
    run = wide / 2 + over
    top_edge = ((0.0, run), (ridge_back, run), (eave_back, 0.0))
    planes = []
    for edge, sign in ((lo - over, 1.0), (hi + over, -1.0)):
        u, v = face.ground(edge, front + over)
        across = face.along()
        planes.append(
            Slope(
                (u, v, ze),
                face.inward(),
                (sign * across[0], sign * across[1]),
                pitch,
                eave_back,
                top_edge,
            )
        )
    hidden, shown = (planes[0], planes[1]) if face.lit else (planes[1], planes[0])
    _roof_plane(p, f, hidden, shade(tiles, 0.84), look.cover, rng)
    peak = top + wide / 2 * pitch
    p.polygon(
        [
            a(lo, base - 0.3, front),
            a(hi, base - 0.3, front),
            a(hi, top, front),
            a(s, peak, front),
            a(lo, top, front),
        ],
        face.tone(wall),
    )
    _casement(p, wall_face, s, base + 0.1, top - 0.05, 0.9, wall, look.trim, bars=look.bars)
    p.polygon(
        [a(near, base - 0.3, front), a(near, top, front), a(near, top, meet(top))],
        shade(wall, cheek_tone),
    )
    _roof_plane(p, f, shown, shade(tiles, SHADED if face.lit else 1.0), look.cover, rng)
    edge = front + over
    _band(
        p,
        f,
        [
            (*face.ground(lo - over, edge), ze),
            (*face.ground(s, edge), zr),
            (*face.ground(hi + over, edge), ze),
        ],
        0.16,
        face.tone(board),
    )


def _ladder(p: Painter, f: Frame, plane: Slope, a: float, b0: float, b1: float) -> None:
    """A sweep's ladder of iron lying up a plane of roof from `b0` to `b1` in from its eave,
    `a` along it, its rails standing a hand clear of the tiles."""
    m = METRE

    def at(da: float, b: float) -> Point:
        u, v, z = plane.spot(a + da, b)
        return f.at(u, v, z + 0.1)

    iron = (112, 116, 120)
    for da in (-0.2, 0.2):
        _bar(p, at(da, b0), at(da, b1), 0.05 * m, iron)
    b = b0 + 0.2
    while b < b1:
        _bar(p, at(-0.2, b), at(0.2, b), 0.04 * m, shade(iron, 1.3))
        b += 0.3


def _lantern(p: Painter, face: Face, s: float, z: float) -> None:
    """A black wall lantern on a bracket beside a door, its glass warm."""
    m = METRE
    _rod(p, face, (s, z - 0.1), (s, z + 0.12), 0.06, (36, 36, 38))
    arm, lamp = face.at(s, z + 0.08), face.at(s, z + 0.08, 0.3)
    _bar(p, arm, lamp, 0.05 * m, face.tone((36, 36, 38)))
    x, y = lamp
    p.polygon(
        [
            (x - 0.1 * m, y),
            (x + 0.1 * m, y),
            (x + 0.12 * m, y + 0.3 * m),
            (x - 0.12 * m, y + 0.3 * m),
        ],
        (36, 36, 38),
    )
    p.polygon(
        [
            (x - 0.07 * m, y + 0.06 * m),
            (x + 0.07 * m, y + 0.06 * m),
            (x + 0.08 * m, y + 0.27 * m),
            (x - 0.08 * m, y + 0.27 * m),
        ],
        LIT,
    )


def _stacks(p: Painter, f: Frame, roof: Roof, plan: HouseLook, rng: random.Random) -> None:
    """A house's chimneys where its look puts them: brick stacks with clay pots, plastered ones
    under slab caps, or a great stone chimney built up outside its gable."""
    for u, v in plan.chimneys:
        ground = (u - 0.4, u + 0.4, v - 0.32, v + 0.32)
        corners = [(ground[a], ground[b]) for a in (0, 1) for b in (2, 3)]
        top = max(roof.height(cu, cv) for cu, cv in corners) + 0.8
        if plan.stack == "plaster":
            _stack(p, f, roof, ground, top, (232, 228, 218), cap=(96, 92, 90), courses=False)
        elif plan.stack == "outside":
            _outside_stack(p, f, v, top, rng)
        else:
            _stack(p, f, roof, ground, top, BRICK, pots=2 if plan.stack == "pots" else 1)


def _outside_stack(p: Painter, f: Frame, v: float, top: float, rng: random.Random) -> None:
    """A great fieldstone chimney built up against the outside of a gable: a broad breast from
    the ground to a sloping shoulder over the hearth, and a stack up past the ridge."""
    breast = (SIDE, SIDE + 0.75, v - 0.75, v + 0.75)
    lit, side = _hall(p, f, breast, 0, 3.4, FIELDSTONE)
    shaft = (SIDE, SIDE + 0.6, v - 0.42, v + 0.42)
    a = f.at
    u0, u1, v0, v1 = breast
    p.polygon(
        [a(u1, v0, 3.4), a(u1, v1, 3.4), a(shaft[1], shaft[3], 4.1), a(shaft[1], shaft[2], 4.1)],
        shade(FIELDSTONE, 0.95),
    )
    p.polygon(
        [a(u0, v0, 3.4), a(u1, v0, 3.4), a(shaft[1], shaft[2], 4.1), a(u0, shaft[2], 4.1)],
        shade(FIELDSTONE, 1.05),
    )
    s_lit, s_side = _hall(p, f, shaft, 4.1, top, FIELDSTONE, shade(FIELDSTONE, 0.7))
    for face, width, z0, z1 in (
        (lit, 0.75, 0, 3.4),
        (side, 1.5, 0, 3.4),
        (s_lit, 0.6, 4.1, top),
        (s_side, 0.84, 4.1, top),
    ):
        z = z0
        while z < z1 - 0.15:
            high = min(rng.uniform(0.24, 0.36), z1 - z)
            s = -rng.uniform(0, 0.2)
            while s < width:
                long = rng.uniform(0.25, 0.5)
                lo, hi = max(s, 0) + 0.03, min(s + long, width) - 0.03
                if hi - lo > 0.06:
                    _pane(
                        p,
                        face,
                        lo,
                        hi,
                        z + 0.03,
                        z + high - 0.03,
                        FIELDSTONE,
                        k=rng.uniform(0.8, 1.12),
                    )
                s += long
            z += high
    _hall(
        p,
        f,
        (shaft[0] - 0.06, shaft[1] + 0.06, shaft[2] - 0.06, shaft[3] + 0.06),
        top,
        top + 0.16,
        STEP,
        shade(STEP, 1.05),
    )


def _porch_roof(
    p: Painter,
    face: Face,
    s: float,
    half: float,
    out: float,
    eave: float,
    gable: RGB,
    tiles: RGB,
    board: RGB,
) -> None:
    """The little gable roof of a porch running out from a wall, its gable `out` from it: the
    plane facing away first, the gable, then the plane facing the viewer."""
    peak = eave + half * 0.9
    a = face.at
    hidden, shown = (
        (s - half - 0.12, s + half + 0.12) if face.lit else (s + half + 0.12, s - half - 0.12)
    )
    tone = SHADED if face.lit else 1.0
    p.polygon(
        [a(s, peak, out + 0.18), a(s, peak, 0), a(hidden, eave, 0), a(hidden, eave, out + 0.18)],
        shade(tiles, 0.8),
    )
    p.polygon([a(s - half, eave, out), a(s + half, eave, out), a(s, peak, out)], face.tone(gable))
    p.polygon(
        [a(s, peak, out + 0.18), a(s, peak, 0), a(shown, eave, 0), a(shown, eave, out + 0.18)],
        shade(tiles, tone),
    )
    for o in (out * 0.35, out * 0.7):
        p.line([a(s, peak, o), a(shown, eave, o)], shade(tiles, tone * 0.8))
    for end in (hidden, shown):
        p.polygon(
            [
                a(s, peak, out + 0.18),
                a(end, eave, out + 0.18),
                a(end, eave - 0.14, out + 0.18),
                a(s, peak - 0.14, out + 0.18),
            ],
            face.tone(board),
        )


def _hood(p: Painter, face: Face, s: float, z: float, tiles: RGB, trim: RGB) -> None:
    """A lean-to canopy over a door on two shaped brackets."""
    half, out, a = 0.82, 0.72, face.at
    for x in (s - half + 0.1, s + half - 0.1):
        _rod(p, face, (x, z - 0.5), (x, z), 0.08, trim, 0.03)
        _bar(p, a(x, z - 0.5, 0.03), a(x, z - 0.04, out - 0.1), 0.07 * METRE, face.tone(trim, 0.9))
    p.polygon(
        [a(s - half, z + 0.32), a(s + half, z + 0.32), a(s + half, z, out), a(s - half, z, out)],
        shade(tiles, 1.04),
    )
    p.polygon(
        [
            a(s - half, z, out),
            a(s + half, z, out),
            a(s + half, z - 0.09, out),
            a(s - half, z - 0.09, out),
        ],
        face.tone(trim),
    )
    end = s + half if face.lit else s - half
    p.polygon(
        [a(end, z + 0.32), a(end, z, out), a(end, z - 0.09, out), a(end, z + 0.22)],
        shade(trim, SHADED * 0.9),
    )


def _gabled_porch(
    p: Painter, f: Frame, face: Face, s: float, floor: float, plan: HouseLook, tiles: RGB
) -> None:
    """An open porch before a door: a stone platform with steps, two turned posts and a little
    gable roof."""
    half, out = 0.95, 1.45
    _steps(p, f, face, s - half - 0.1, s + half + 0.1, floor, out + 0.35)
    eave = floor + 2.4
    for x in (s - half + 0.12, s + half - 0.12):
        _rod(p, face, (x, floor), (x, eave), 0.14, plan.trim, out - 0.1)
        _rod(p, face, (x, floor), (x, floor + 0.2), 0.2, plan.trim, out - 0.1)
    board = plan.board or plan.trim
    _porch_roof(p, face, s, half, out, eave, plan.trim, tiles, board)


def _glazed_porch(
    p: Painter, f: Frame, face: Face, s: float, plan: HouseLook, wall: RGB, tiles: RGB
) -> None:
    """A glazed entrance porch before a door: a timber box on a plinth glazed in small panes on
    its front and side, a glazed door, and a gable roof of its own."""
    half, out, high = 1.15, 1.7, 2.7
    lit, side = _hall(p, f, face.jut(s - half, s + half, out), 0, high, plan.trim)
    for porch, long in ((lit, 2 * half), (side, out)):
        _pane(p, porch, 0, long, 0, 0.45, plan.dressing)
        panes = (
            [(0.12, long / 2 - 0.5), (long / 2 + 0.5, long - 0.12)]
            if porch is lit
            else [(0.12, long - 0.12)]
        )
        for a, b in panes:
            _pane(p, porch, a, b, 1.0, 2.4, shade(WINDOW, 1.15))
            for k in range(1, 3):
                x = a + (b - a) * k / 3
                _rod(p, porch, (x, 1.0), (x, 2.4), 0.05, plan.trim)
            _rod(p, porch, (a, 1.95), (b, 1.95), 0.05, plan.trim)
            _ledge(p, porch, a - 0.05, b + 0.05, 1.0, 0.1, 0.06, SILL)
    _door(p, lit, half, 0.9, 0.45, 2.05, plan.trim, plan.door, plan.trim, glazed=True)
    _steps(p, f, lit, half - 0.6, half + 0.6, 0.45, 0.6)
    board = plan.board or shade(tiles, 0.5)
    _porch_roof(p, face, s, half + 0.12, out, high, plan.trim, tiles, board)


def _veranda(
    p: Painter, f: Frame, face: Face, plan: HouseLook, tiles: RGB, rng: random.Random
) -> None:
    """A timber veranda along a wall: a deck on posts with a railing of balusters, steps down
    at the door and a lean-to roof of sheet metal."""
    s0, s1, out, deck = 0.25, SIDE - 0.25, 1.9, 0.5
    wood = (176, 142, 100)
    _hall(p, f, face.jut(s0, s1, out), 0, deck, shade(wood, 0.8), wood)
    door = plan.door_at
    u0, u1, _, _ = face.jut(door - 0.65, door + 0.65, out + 0.7)
    for k, reach in enumerate((out + 0.7, out + 0.35)):
        _hall(
            p,
            f,
            (u0, u1, -reach, -out + 0.05),
            0,
            deck * (k + 1) / 2,
            shade(wood, 0.9),
            shade(wood, 1.1),
        )
    posts = [s0 + 0.1, door - 0.75, door + 0.75, s1 - 0.1]
    rail = deck + 0.85
    for a, b in pairwise(posts):
        if abs((a + b) / 2 - door) < 0.2:
            continue
        x = a + 0.15
        while x < b - 0.1:
            _rod(p, face, (x, deck), (x, rail), 0.05, plan.trim, out - 0.12)
            x += 0.17
        _rod(p, face, (a, rail), (b, rail), 0.09, plan.trim, out - 0.1)
    for x in posts:
        _rod(p, face, (x, deck), (x, 2.75), 0.14, plan.trim, out - 0.1)
    top = ((0.0, out + 0.2), (s1 - s0 + 0.3, out + 0.2))
    lean = Slope(
        (s0 - 0.15, -out - 0.2, 2.72), (1, 0), (0, 1), 0.35 / (out + 0.2), s1 - s0 + 0.3, top
    )
    _roof_plane(p, f, lean, shade(tiles, 1.05), "seam", rng)
    _band(p, f, [lean.spot(0, 0), lean.spot(lean.length, 0)], 0.16, plan.trim)
    a = face.at
    p.polygon(
        [
            a(s1 + 0.15, 3.07),
            a(s1 + 0.15, 2.72, out + 0.2),
            a(s1 + 0.15, 2.56, out + 0.2),
            a(s1 + 0.15, 2.9),
        ],
        shade(plan.trim, SHADED),
    )


def _balcony(p: Painter, f: Frame, face: Face, rng: random.Random) -> None:
    """A carved timber balcony along a chalet's upper floor on brackets, its boards cut in a
    pattern, with geraniums all along its rail."""
    s0, s1, out, floor = 0.35, SIDE - 0.35, 1.0, 2.95
    wood = (128, 82, 46)
    for x in (0.9, 3.0, 5.0, 7.1):
        _bar(
            p,
            face.at(x, floor - 0.9),
            face.at(x, floor - 0.1, out - 0.15),
            0.12 * METRE,
            face.tone(wood, 0.9),
        )
    _hall(p, f, face.jut(s0, s1, out), floor - 0.16, floor, shade(wood, 0.9), shade(wood, 1.2))
    rail = floor + 1.0
    x = s0 + 0.06
    while x < s1 - 0.05:
        _rod(p, face, (x, floor), (x, rail), 0.12, wood, out - 0.04)
        x += 0.19
    lit_end = Face(f, face.u + s1, face.v - out, False)
    x = 0.08
    while x < out - 0.05:
        _rod(p, lit_end, (x, floor), (x, rail), 0.12, wood)
        x += 0.19
    _ledge(p, face, s0, s1 + 0.02, rail + 0.06, out, 0.1, shade(wood, 1.15))
    spots = [
        face.at(s0 + 0.2 + 0.36 * k, rail + 0.12, out - 0.1) for k in range(int((s1 - s0) / 0.36))
    ]
    _blooms(p, spots, GERANIUM, rng)


def _bay(
    p: Painter,
    f: Frame,
    face: Face,
    s: float,
    plan: HouseLook,
    wall: RGB,
    tiles: RGB,
    rng: random.Random,
) -> None:
    """A bay window jutting from the ground floor: three lights in its front, one in its side,
    under a lean-to roof of its own."""
    half, out, high = 1.05, 0.75, 2.75
    lit, side = _hall(p, f, face.jut(s - half, s + half, out), 0, high, wall)
    for bay, long in ((lit, 2 * half), (side, out)):
        if plan.facing == "brick":
            _brickwork(p, Wall(bay, long, high), 0.45, high, wall, rng)
        _pane(p, bay, 0, long, 0, 0.45, plan.dressing)
    _casement(p, lit, half, 0.95, 2.4, 1.6, wall, plan.trim, bars="sash", surround=plan.dressing)
    _casement(p, side, out / 2, 0.95, 2.4, 0.42, wall, plan.trim, bars="transom")
    top = ((0.0, out + 0.15), (2 * half + 0.3, out + 0.15))
    lean = Slope(
        (face.u + s - half - 0.15, face.v - out - 0.15, high),
        (1, 0),
        (0, 1),
        0.6 / (out + 0.15),
        2 * half + 0.3,
        top,
    )
    _roof_plane(p, f, lean, shade(tiles, 1.04), plan.cover, rng)
    _band(p, f, [lean.spot(0, 0), lean.spot(lean.length, 0)], 0.14, plan.trim)
    a = face.at
    e = s + half + 0.15
    p.polygon(
        [
            a(e, high + 0.6),
            a(e, high, out + 0.15),
            a(e, high - 0.14, out + 0.15),
            a(e, high + 0.46),
        ],
        shade(plan.trim, SHADED),
    )


def _arc(x: float, y: float, r: float, z: float) -> list[Point]:
    """The front half of a level circle of radius `r` units round an upright axis at (x, y),
    `z` units up it."""
    return [
        (x + r * math.cos(t), y - z + r / 2 * math.sin(t))
        for t in [math.pi * k / 8 for k in range(9)]
    ]


def _water_butt(p: Painter, f: Frame, u: float, v: float) -> None:
    """An oak water butt bound with iron hoops, catching what runs down the downpipe."""
    m = METRE
    x, y = f.at(u, v)
    r, tall = 0.34 * m, 0.95 * m
    p.blob(x - r * 1.3, y - r * 0.4, x + r * 1.5, y + r * 0.7, (70, 74, 52), 140)
    _turned(p, x, y, [(0, r * 0.9), (tall * 0.5, r), (tall, r * 0.9)], (136, 94, 58), (46, 58, 66))
    for z in (0.18 * m, 0.72 * m):
        hoop = _arc(x, y, r * (0.95 if z < 0.5 * m else 0.93), z)
        for a, b in pairwise(hoop):
            _bar(p, a, b, 0.05 * m, (60, 56, 54))


def _bench(p: Painter, face: Face, s: float, long: float = 1.5) -> None:
    """A wooden bench set against a wall, its seat on two legs and its back on the wall."""
    wood = (150, 108, 70)
    a = face.at
    for x in (s + 0.12, s + long - 0.12):
        _rod(p, face, (x, 0), (x, 0.44), 0.07, shade(wood, 0.6), 0.5)
        _rod(p, face, (x, 0), (x, 0.44), 0.07, shade(wood, 0.6), 0.2)
    for z in (0.62, 0.84):
        _rod(p, face, (s, z), (s + long, z), 0.1, shade(wood, 0.9), 0.1)
    p.polygon(
        [a(s, 0.46, 0.14), a(s + long, 0.46, 0.14), a(s + long, 0.46, 0.56), a(s, 0.46, 0.56)],
        shade(wood, 1.08),
    )
    p.polygon(
        [a(s, 0.46, 0.56), a(s + long, 0.46, 0.56), a(s + long, 0.4, 0.56), a(s, 0.4, 0.56)],
        face.tone(wood, 0.8),
    )


def _woodpile(p: Painter, f: Frame, v0: float, v1: float, high: float = 1.4) -> None:
    """Logs stacked against the shaded wall under a lean-to of boards, their sawn ends out."""
    ground = (SIDE, SIDE + 0.6, v0, v1)
    _hall(p, f, ground, 0, high, shade(LOG, 0.55), shade(LOG, 0.7))
    face = Face(f, SIDE + 0.6, v0, False)
    m = METRE
    rng = random.Random(round(v0 * 100))
    z, row = 0.1, 0
    while z < high - 0.06:
        s = 0.09 + (0.08 if row % 2 else 0)
        while s < v1 - v0 - 0.06:
            x, y = face.at(s, z)
            r = rng.uniform(0.07, 0.09) * m
            p.blob(x - r, y - r, x + r, y + r, shade(LOG, rng.uniform(0.92, 1.1)))
            p.blob(x - r * 0.3, y - r * 0.3, x + r * 0.3, y + r * 0.3, shade(LOG, 0.78))
            s += 0.17
        z += 0.15
        row += 1
    a = f.at
    boards = (120, 96, 70)
    p.polygon(
        [
            a(SIDE, v0 - 0.1, high + 0.45),
            a(SIDE, v1 + 0.1, high + 0.45),
            a(SIDE + 0.85, v1 + 0.1, high + 0.12),
            a(SIDE + 0.85, v0 - 0.1, high + 0.12),
        ],
        boards,
    )
    p.polygon(
        [
            a(SIDE + 0.85, v0 - 0.1, high + 0.12),
            a(SIDE + 0.85, v1 + 0.1, high + 0.12),
            a(SIDE + 0.85, v1 + 0.1, high + 0.02),
            a(SIDE + 0.85, v0 - 0.1, high + 0.02),
        ],
        shade(boards, SHADED),
    )


def _fence(
    p: Painter,
    f: Frame,
    start: tuple[float, float],
    end: tuple[float, float],
    gap: tuple[float, float] | None = None,
) -> None:
    """A white picket fence on the ground from `start` to `end` (u, v), posts and two rails
    with pickets nailed to them, open at `gap` (from where to where along it)."""
    (u0, v0), (u1, v1) = start, end
    long = math.hypot(u1 - u0, v1 - v0)

    def at(t: float, z: float) -> Point:
        return f.at(u0 + (u1 - u0) * t / long, v0 + (v1 - v0) * t / long, z)

    lit = abs(u1 - u0) > abs(v1 - v0)
    tone = 1.0 if lit else SHADED
    rails = [(0.0, long)] if gap is None else [(0.0, gap[0]), (gap[1], long)]
    for a, b in rails:
        for z in (0.32, 0.72):
            _bar(p, at(a, z), at(b, z), 0.06 * METRE, shade(PICKET, 0.72 * tone))
        t = a + 0.08
        while t < b - 0.04:
            _bar(p, at(t, 0.02), at(t, 0.9), 0.09 * METRE, shade(PICKET, 0.94 * tone))
            t += 0.3
        for t in (a, b):
            _bar(p, at(t, 0), at(t, 1.05), 0.11 * METRE, shade(PICKET, 0.9 * tone))


def _hedge(
    p: Painter, f: Frame, ground: tuple[float, float, float, float], high: float, rng: random.Random
) -> None:
    """A clipped hedge of privet on `ground`, leafy all over."""
    lit, side = _hall(p, f, ground, 0, high, HEDGE, shade(HEDGE, 1.18))
    m = METRE
    u0, u1, v0, v1 = ground
    for face, long in ((lit, u1 - u0), (side, v1 - v0)):
        for _ in range(int(long * high * 9)):
            x, y = face.at(rng.uniform(0.05, long - 0.05), rng.uniform(0.05, high - 0.05))
            r = rng.uniform(0.07, 0.13) * m
            p.blob(x - r, y - r, x + r, y + r, face.tone(HEDGE, rng.choice((0.82, 1.1, 1.22))))
    for _ in range(int((u1 - u0) * (v1 - v0) * 10)):
        x, y = f.at(rng.uniform(u0 + 0.1, u1 - 0.1), rng.uniform(v0 + 0.1, v1 - 0.1), high)
        r = rng.uniform(0.08, 0.14) * m
        p.blob(x - r, y - r * 0.6, x + r, y + r * 0.6, shade(HEDGE, rng.choice((1.1, 1.3, 1.4))))


def _drystone(
    p: Painter, f: Frame, ground: tuple[float, float, float, float], high: float, rng: random.Random
) -> None:
    """A low wall of fieldstones laid dry, with coping stones on edge along its top."""
    lit, side = _hall(p, f, ground, 0, high, shade(FIELDSTONE, 0.7), shade(FIELDSTONE, 1.05))
    u0, u1, v0, v1 = ground
    for face, long in ((lit, u1 - u0), (side, v1 - v0)):
        _rubble(p, Wall(face, long, high), 0, high, rng)
    for k in range(int((u1 - u0) / 0.22)):
        u = u0 + 0.11 + 0.22 * k
        _bar(
            p,
            f.at(u, v0 + 0.05, high),
            f.at(u, v1 - 0.05, high + 0.12),
            0.16 * METRE,
            shade(FIELDSTONE, rng.uniform(0.95, 1.2)),
        )


def _pot(p: Painter, f: Frame, u: float, v: float, flower: RGB, rng: random.Random) -> None:
    """A clay flower pot standing on the ground, full of flowers."""
    m = METRE
    x, y = f.at(u, v)
    _turned(p, x, y, [(0, 0.13 * m), (0.32 * m, 0.19 * m)], TERRACOTTA)
    _blooms(p, [(x, y - 0.4 * m)], flower, rng)


def _bed(
    p: Painter, f: Frame, ground: tuple[float, float, float, float], flower: RGB, rng: random.Random
) -> None:
    """A bed of dug earth edged with boards, planted in rows."""
    u0, u1, v0, v1 = ground
    a = f.at
    p.polygon([a(u0, v0), a(u1, v0), a(u1, v1), a(u0, v1)], (92, 72, 52))
    p.polygon([a(u0, v0), a(u1, v0), a(u1, v0, 0.12), a(u0, v0, 0.12)], (140, 112, 78))
    v = v0 + 0.3
    while v < v1 - 0.2:
        spots = [
            a(u, v, 0.15)
            for u in [u0 + 0.25 + 0.42 * k for k in range(int((u1 - u0 - 0.3) / 0.42) + 1)]
        ]
        _blooms(p, spots, flower, rng)
        v += 0.5


def _laundry(p: Painter, f: Frame, u: float, v0: float, v1: float) -> None:
    """A washing line on two posts with the wash pegged out on it."""
    m = METRE
    post = (120, 100, 80)
    for v in (v0, v1):
        _bar(p, f.at(u, v), f.at(u, v, 1.9), 0.09 * m, post)
    line = [
        f.at(u, v0 + (v1 - v0) * t / 10, 1.82 - 0.12 * math.sin(math.pi * t / 10))
        for t in range(11)
    ]
    for a, b in pairwise(line):
        _bar(p, a, b, 0.025 * m, (210, 210, 206))
    wash: list[RGB] = [
        (240, 240, 236),
        (120, 150, 200),
        (236, 236, 232),
        (214, 84, 72),
        (240, 236, 214),
    ]
    for k, (t0, t1) in enumerate(((1.0, 2.6), (3.0, 3.9), (4.3, 6.0), (6.4, 7.2), (7.6, 9.0))):
        a, b = line[round(t0)], line[round(t1)]
        drop = (0.55 if k % 2 == 0 else 0.4) * m
        p.polygon([a, b, (b[0], b[1] + drop), (a[0], a[1] + drop)], shade(wash[k], SHADED))


def _bicycle(p: Painter, face: Face, s: float) -> None:
    """A black bicycle leaning on a wall."""
    m = METRE
    r, o, frame = 0.34, 0.32, (34, 70, 120)
    rim = (36, 36, 40)
    for c in (s, s + 1.08):
        ring = [
            face.at(c + r * math.cos(t), r + r * math.sin(t), o)
            for t in [math.pi * k / 8 for k in range(17)]
        ]
        for a, b in pairwise(ring):
            _bar(p, a, b, 0.06 * m, rim)
    joints = {
        "rear": (s, r),
        "crank": (s + 0.46, r - 0.04),
        "seat": (s + 0.36, 0.86),
        "head": (s + 0.94, 0.88),
        "front": (s + 1.08, r),
    }
    for a, b in (
        ("rear", "crank"),
        ("rear", "seat"),
        ("crank", "seat"),
        ("crank", "head"),
        ("seat", "head"),
        ("head", "front"),
    ):
        _bar(p, face.at(*joints[a], o), face.at(*joints[b], o), 0.06 * m, face.tone(frame))
    _bar(p, face.at(s + 0.3, 0.94, o), face.at(s + 0.44, 0.95, o), 0.08 * m, (40, 30, 26))
    _bar(p, face.at(s + 0.9, 1.0, o), face.at(s + 0.98, 1.02, o - 0.2), 0.05 * m, rim)


def _kennel(p: Painter, f: Frame, u: float, v: float) -> None:
    """A dog's kennel of boards with a felt roof, its round door facing the viewer."""
    wood, felt = (164, 120, 76), (70, 96, 72)
    ground = (u, u + 0.85, v, v + 1.0)
    lit, _ = _hall(p, f, ground, 0, 0.6, wood)
    a = lit.at
    door = [
        a(0.425 + 0.2 * math.cos(math.pi * k / 8), 0.32 + 0.2 * math.sin(math.pi * k / 8))
        for k in range(9)
    ]
    p.polygon([a(0.625, 0.03), *door, a(0.225, 0.03)], (40, 32, 28))
    _porch_roof(p, Face(f, u, v + 1.0, True), 0.425, 0.425, 1.0, 0.6, wood, felt, shade(wood, 0.8))


def _barrow(p: Painter, f: Frame, u: float, v: float) -> None:
    """A wheelbarrow standing on its leg and wheel, its tray full of earth."""
    m = METRE
    a = f.at
    tray = (78, 118, 88)
    for side in (-0.22, 0.22):
        _bar(p, a(u - 0.35, v + side, 0.38), a(u - 0.38, v + side, 0.0), 0.05 * m, (60, 60, 62))
    p.polygon(
        [
            a(u - 0.5, v - 0.32, 0.58),
            a(u + 0.35, v - 0.32, 0.58),
            a(u + 0.2, v - 0.2, 0.3),
            a(u - 0.35, v - 0.2, 0.3),
        ],
        tray,
    )
    p.polygon(
        [
            a(u + 0.35, v - 0.32, 0.58),
            a(u + 0.35, v + 0.32, 0.58),
            a(u + 0.2, v + 0.2, 0.3),
            a(u + 0.2, v - 0.2, 0.3),
        ],
        shade(tray, SHADED),
    )
    p.polygon(
        [
            a(u - 0.5, v - 0.32, 0.58),
            a(u + 0.35, v - 0.32, 0.58),
            a(u + 0.35, v + 0.32, 0.58),
            a(u - 0.5, v + 0.32, 0.58),
        ],
        (96, 76, 54),
    )
    x, y = a(u + 0.52, v, 0.2)
    r = 0.2 * m
    p.ellipse(x - r * 0.9, y - r, x + r * 0.9, y + r, (40, 40, 42))
    p.blob(x - r * 0.3, y - r * 0.3, x + r * 0.3, y + r * 0.3, (120, 120, 124))
    for side in (-0.24, 0.24):
        _bar(
            p,
            a(u - 0.5, v + side, 0.56),
            a(u - 1.15, v + side * 1.1, 0.66),
            0.05 * m,
            (110, 82, 54),
        )


def _path(p: Painter, f: Frame, u: float, v: float, reach: float) -> None:
    """A gravel path from a door's step out over the garden, edged with grass."""
    a = f.at
    gravel = (196, 186, 160)
    p.polygon(
        [a(u - 0.55, v), a(u + 0.55, v), a(u + 0.7, v - reach), a(u - 0.7, v - reach)], gravel
    )
    rng = random.Random(round(u * 37 + reach))
    for _ in range(int(reach * 8)):
        t = rng.uniform(0, 1)
        x, y = a(u + rng.uniform(-0.5, 0.5) * (1 + 0.25 * t), v - reach * t)
        r = 0.05 * METRE
        p.blob(x - r, y - r * 0.6, x + r, y + r * 0.6, shade(gravel, rng.choice((0.82, 1.1))))


def _garden(p: Painter, f: Frame, item: tuple[str | float, ...], rng: random.Random) -> None:
    """One of the things that stand about a house's garden: its name and where it stands."""
    name, *at = item
    n = [float(x) for x in at]
    lit = Face(f, 0, 0, True)
    if name == "butt":
        _water_butt(p, f, n[0], n[1])
    elif name == "bench":
        _bench(p, lit, n[0])
    elif name == "logs":
        _woodpile(p, f, n[0], n[1])
    elif name == "picket":
        _fence(p, f, (n[0], n[2]), (n[1], n[2]), (n[3] - n[0], n[4] - n[0]))
    elif name == "side_picket":
        _fence(p, f, (n[0], n[1]), (n[0], n[2]))
    elif name == "hedge":
        _hedge(p, f, (n[0], n[1], n[2] - 0.55, n[2]), 0.85, rng)
    elif name == "wall":
        _drystone(p, f, (n[0], n[1], n[2] - 0.45, n[2]), 0.7, rng)
    elif name == "pots":
        for k, flower in enumerate((GERANIUM, PETUNIA, MARIGOLD)):
            _pot(p, f, n[0] + 0.45 * k, n[1] - 0.12 * (k % 2), flower, rng)
    elif name == "bed":
        _bed(p, f, (n[0], n[1], n[2] - 1.2, n[2]), PETUNIA if n[0] < 3 else MARIGOLD, rng)
    elif name == "laundry":
        _laundry(p, f, n[0], n[1], n[2])
    elif name == "bicycle":
        _bicycle(p, lit, n[0])
    elif name == "path":
        _path(p, f, n[0], n[1], n[2])
    elif name == "kennel":
        _kennel(p, f, n[0], n[1])
    elif name == "barrow":
        _barrow(p, f, n[0], n[1])


def _arch_head(p: Painter, face: Face, s: float, z: float, wide: float, colour: RGB) -> None:
    """A segmental arch of brick on edge over an opening `wide` across centred `s` along a wall,
    springing `z` up it, its bricks set out radially."""
    half = wide / 2 + 0.08
    rise = 0.18

    def curve(lift: float, t: float) -> Point:
        return face.at(s + half * t, z + lift + rise * (1 - t * t))

    ts = [k / 6 - 1 for k in range(13)]
    p.polygon(
        [curve(0.0, t) for t in ts] + [curve(0.24, t) for t in reversed(ts)], face.tone(colour)
    )
    for t in ts[1:-1]:
        _bar(p, curve(0.0, t), curve(0.24, t), 0.03 * METRE, face.tone(colour, 0.78))


def _openings(
    p: Painter, f: Frame, lit: Face, side: Face, plan: HouseLook, wall: RGB, rng: random.Random
) -> None:
    """A house's windows and door, set out by its look on its two walls."""
    front = plan.roof in ("front", "stepped")
    raised = plan.storeys == "raised"
    floor = 1.0 if raised else 0.45
    low = (1.55, 3.2) if raised else (1.0, 2.4)
    for face, axes, eaves in ((lit, plan.axes, not front), (side, (2.3, 5.7), front)):
        door = plan.door_at if (face is side) == plan.side_door else None
        if raised and eaves:
            high, wide = (3.75, 4.3), 0.75
        elif raised:
            high, wide = (3.9, 4.7), 0.9
        else:
            high, wide = ((3.2, 4.35) if eaves else (3.3, 4.6)), 1.0
        if plan.porch == "balcony" and face is lit:
            high = (2.95, 4.75)
        for s in axes:
            if s != door and not (plan.porch == "bay" and face is lit and s == axes[0]):
                _window(p, face, s, low, 1.0, plan, wall, rng, True)
            if raised:
                _pane(p, face, s - 0.32, s + 0.32, 0.28, 0.7, shade(wall, 0.4))
                for x in (s - 0.12, s + 0.12):
                    _rod(p, face, (x, 0.28), (x, 0.7), 0.04, (50, 50, 54))
            _window(p, face, s, high, wide, plan, wall, rng, False)
        if door is not None:
            _door(
                p,
                face,
                door,
                1.0,
                floor,
                2.15,
                wall,
                plan.door,
                plan.trim,
                glazed=plan.door_style == "glazed",
                fanlight=plan.door_style == "fanlight",
                planks=plan.door_style == "planks",
            )
            if plan.facing == "brick" and plan.door_style != "fanlight":
                _arch_head(p, face, door, floor + 2.25, 1.2, shade(wall, 1.12))


def _window(
    p: Painter,
    face: Face,
    s: float,
    span: tuple[float, float],
    wide: float,
    plan: HouseLook,
    wall: RGB,
    rng: random.Random,
    ground: bool,
) -> None:
    """One of a house's windows in its look, with a brick arch over it on a brick house."""
    _casement(
        p,
        face,
        s,
        span[0],
        span[1],
        wide,
        wall,
        plan.trim,
        bars=plan.bars,
        shutters=plan.shutters if ground or plan.facing == "chalet" else None,
        surround=plan.surround,
        flowers=plan.flowers if ground else None,
        curtain=rng.choice(CURTAINS),
        rng=rng,
        sill=SILL if plan.facing != "boards" else plan.trim,
    )
    if plan.facing == "brick":
        _arch_head(p, face, s, span[1] + 0.06, wide, shade(wall, 1.12))
    elif plan.facing == "stone":
        _pane(p, face, s - wide / 2 - 0.2, s + wide / 2 + 0.2, span[1] + 0.02, span[1] + 0.3, STEP)


def _porch(
    p: Painter,
    f: Frame,
    lit: Face,
    side: Face,
    plan: HouseLook,
    wall: RGB,
    tiles: RGB,
    floor: float,
    rng: random.Random,
) -> None:
    """What stands before a house's door: a hood over it, an open or a glazed porch, a
    veranda, a balcony over it, a bay window beside it, or only steps and a path."""
    face = side if plan.side_door else lit
    s = plan.door_at
    if plan.porch == "veranda":
        _veranda(p, f, face, plan, tiles, rng)
        return
    if plan.porch == "balcony":
        _balcony(p, f, lit, rng)
    elif plan.porch == "bay":
        _bay(p, f, lit, plan.axes[0], plan, wall, tiles, rng)
    if plan.porch == "gabled":
        _gabled_porch(p, f, face, s, floor, plan, tiles)
    elif plan.porch == "glazed":
        _glazed_porch(p, f, face, s, plan, wall, tiles)
    else:
        _steps(p, f, face, s - 0.68, s + 0.68, floor, floor / 0.18 * 0.3 + 0.1)
        if plan.porch == "hood":
            _hood(p, face, s, floor + 2.45, tiles, plan.trim)


def house(wall: RGB, roof: RGB, look: int = 0) -> Sprite:
    """One of the village and small-town houses, 8 by 8 m with walls 5.3 m high and a roof
    rising 5.3 m over them: the measure of every building (parts.METRE). `look` picks which of
    HOUSE_LOOKS it is built to."""
    plan = HOUSE_LOOKS[look]
    rng = random.Random(look * 7919 + 101)
    p = Painter(24, 22, (12, 15))
    f = Frame(-6, 0)
    p.shadow(6.5, 2.2)
    lit, side = _hall(p, f, (0, SIDE, 0, SIDE), 0, WALL_HIGH, wall)
    floor = 1.0 if plan.storeys == "raised" else 0.45
    for face in (lit, side):
        _face_wall(p, Wall(face, SIDE, WALL_HIGH), plan, wall, floor, rng)
        if plan.facing == "boards":
            for s0, s1 in ((0, 0.18), (SIDE - 0.18, SIDE)):
                _pane(p, face, s0, s1, floor, WALL_HIGH, plan.trim)
        if plan.quoins:
            _quoins(p, face, SIDE, floor, WALL_HIGH, plan.dressing)
        if plan.bands is not None:
            for z in (floor + 0.3, 2.9, WALL_HIGH - 0.5):
                _pane(p, face, 0, SIDE, z, z + 0.22, plan.bands)
        _pane(p, face, 0, SIDE, 0, floor, plan.dressing)
        _ledge(p, face, 0, SIDE, floor, 0.06, 0.08, shade(plan.dressing, 1.06))
    _openings(p, f, lit, side, plan, wall, rng)
    front = plan.roof in ("front", "stepped")
    eave = WALL_HIGH + LIFT - EAVE * PITCH
    for face, eaves in (
        (lit, not front or plan.roof == "hip"),
        (side, front or plan.roof == "hip"),
    ):
        if eaves:
            _shadow(p, face, 0, SIDE, eave - 0.35, WALL_HIGH, 0.26)
    built = ROOFS_BY_FORM[plan.roof](p, f, plan, wall, roof, rng)
    if front:
        _downpipe(p, side, 0.24, eave, EAVE + 0.1)
    elif plan.porch != "veranda":
        _downpipe(p, lit, SIDE - 0.24, eave, EAVE + 0.1)
    for u in plan.dormers:
        _dormer(p, f, built.planes[0], lit, u, plan, wall, roof, rng)
    if plan.ladder:
        u, v = plan.chimneys[0]
        plane = built.planes[0]
        _ladder(p, f, plane, u - plane.origin[0], 0.5, v - plane.origin[1] - 0.75)
    _stacks(p, f, built, plan, rng)
    _porch(p, f, lit, side, plan, wall, roof, floor, rng)
    if plan.lamp:
        _lantern(p, side if plan.side_door else lit, plan.door_at + 0.85, floor + 1.9)
    for item in plan.garden:
        _garden(p, f, item, rng)
    return p.sprite()


HOUSE_LOOKS: tuple[HouseLook, ...] = (
    HouseLook(
        porch="hood",
        flowers=GERANIUM,
        garden=(("butt", 7.72, -0.42), ("path", 4.0, -0.9, 1.6)),
    ),
    HouseLook(
        facing="brick",
        cover="slate",
        bars="sash",
        door=(44, 66, 108),
        lamp=True,
        door_style="fanlight",
        chimneys=((0.5, 4.0), (7.5, 4.0)),
        stack="brick",
        dressing=(176, 170, 158),
        garden=(
            ("picket", -0.6, 9.2, -2.4, 3.3, 4.7),
            ("side_picket", 9.2, -2.4, 3.0),
            ("path", 4.0, -1.0, 1.4),
        ),
    ),
    HouseLook(
        facing="timber",
        cover="plain",
        trim=(232, 226, 210),
        door=(112, 62, 40),
        door_style="planks",
        flowers=GERANIUM,
        chimneys=((3.0, 4.0),),
        stack="plaster",
        dressing=(160, 152, 140),
        garden=(("bench", 4.75), ("kennel", 8.7, 4.6)),
    ),
    HouseLook(
        roof="front",
        axes=(1.6, 4.0, 6.4),
        quoins=True,
        dressing=(236, 226, 200),
        board=(240, 236, 226),
        side_door=True,
        door_at=2.3,
        door=(70, 96, 70),
        porch="gabled",
        chimneys=((4.0, 5.6),),
        garden=(("hedge", 0.4, 7.0, -1.25),),
    ),
    HouseLook(
        roof="hip",
        cover="slate",
        storeys="raised",
        shutters=(62, 102, 74),
        door=(62, 50, 46),
        door_style="glazed",
        porch="gabled",
        dormers=(4.0,),
        chimneys=((2.7, 4.0), (5.3, 4.0)),
        stack="plaster",
        garden=(("bed", 0.4, 2.6, -1.2), ("bed", 5.4, 7.6, -1.2), ("path", 4.0, -2.2, 0.8)),
    ),
    HouseLook(
        facing="boards",
        cover="seam",
        trim=PICKET,
        surround=PICKET,
        bars="sash",
        door=(52, 84, 120),
        door_style="glazed",
        porch="veranda",
        chimneys=((2.4, 4.0),),
        stack="brick",
        dressing=(120, 112, 104),
        garden=(("logs", 1.8, 5.6),),
    ),
    HouseLook(
        facing="stone",
        cover="slate",
        trim=(236, 232, 220),
        door=(48, 84, 62),
        door_style="planks",
        chimneys=((SIDE, 4.0),),
        stack="outside",
        loft=False,
        dressing=(150, 144, 132),
        garden=(("wall", 0.0, 3.1, -1.5), ("wall", 4.9, 7.6, -1.5), ("barrow", 9.4, 1.6)),
    ),
    HouseLook(
        roof="half_hip",
        cover="plain",
        ladder=True,
        shutters=(64, 104, 74),
        dormers=(4.0,),
        shed_dormer=True,
        porch="hood",
        door=(90, 58, 42),
        chimneys=((5.9, 4.0),),
        garden=(("pots", 2.6, -0.55), ("bench", 4.85)),
    ),
    HouseLook(
        facing="brick",
        roof="front",
        cover="slate",
        bars="sash",
        axes=(2.1, 5.9),
        door_at=5.9,
        door=(120, 40, 40),
        door_style="fanlight",
        porch="bay",
        lamp=True,
        board=(240, 236, 226),
        bands=(150, 64, 48),
        dressing=(160, 154, 142),
        chimneys=((4.0, 5.8),),
        garden=(("bed", 0.4, 3.4, -1.4), ("path", 5.9, -1.0, 1.4)),
    ),
    HouseLook(
        facing="chalet",
        roof="front",
        cover="seam",
        trim=(236, 230, 214),
        shutters=(56, 96, 64),
        door=(110, 70, 42),
        door_style="planks",
        porch="balcony",
        axes=(1.6, 4.0, 6.4),
        chimneys=((4.0, 6.2),),
        stack="plaster",
        dressing=(146, 138, 126),
        board=(120, 78, 44),
        garden=(("logs", 0.8, 4.6),),
    ),
    HouseLook(
        storeys="raised",
        dormers=(2.0, 6.0),
        ladder=True,
        porch="glazed",
        door=(70, 90, 120),
        chimneys=((4.0, 4.0),),
        stack="plaster",
        dressing=(170, 166, 154),
        garden=(("laundry", 9.4, 0.6, 5.4),),
    ),
    HouseLook(
        facing="brick",
        roof="stepped",
        cover="pantile",
        lamp=True,
        bars="sash",
        axes=(1.6, 4.0, 6.4),
        door_at=6.4,
        door=(42, 96, 70),
        door_style="planks",
        dressing=(150, 146, 138),
        chimneys=((4.0, 6.4),),
        stack="brick",
        garden=(("bench", 0.9), ("bicycle", 4.55)),
    ),
)


TENEMENT_HIGH = 10 / METRE
IRON: RGB = (46, 46, 50)
GILT: RGB = (226, 186, 84)
COPPER_GREEN: RGB = (98, 150, 132)
SHOP_GLASS: RGB = (70, 86, 104)
LEAD_GREY: RGB = (120, 128, 134)


@dataclass(frozen=True)
class TenementLook:
    """How one of the tenements is built: the form of its roof (a gable along its front with
    dormers, a mansard, a hipped roof behind a corner turret or a baroque gable to the front),
    the stucco of its dressings, whether its walls are of brick, and the paint of its shop, the
    stripes of its awnings and the goods in its windows."""

    roof: str
    dressing: RGB
    shop: RGB
    awning: RGB
    goods: tuple[RGB, ...]
    brick: bool = False


TENEMENT_LOOKS: tuple[TenementLook, ...] = (
    TenementLook(
        "gable",
        dressing=(246, 232, 194),
        shop=(34, 72, 54),
        awning=(178, 52, 46),
        goods=((214, 160, 82), (190, 120, 56), (236, 206, 140)),
    ),
    TenementLook(
        "mansard",
        dressing=(236, 226, 202),
        shop=(112, 34, 42),
        awning=(52, 104, 70),
        goods=((70, 110, 170), (200, 60, 60), (236, 222, 190), (60, 60, 64)),
        brick=True,
    ),
    TenementLook(
        "turret",
        dressing=(214, 200, 166),
        shop=(38, 56, 100),
        awning=(60, 88, 150),
        goods=((226, 190, 90), (200, 200, 210), (140, 60, 120)),
    ),
    TenementLook(
        "baroque",
        dressing=(246, 242, 228),
        shop=(122, 78, 40),
        awning=(204, 128, 36),
        goods=((150, 90, 50), (220, 200, 160), (110, 60, 40)),
    ),
)


def _striped(
    p: Painter, face: Face, s0: float, s1: float, z: float, reach: float, colour: RGB
) -> None:
    """A striped canvas awning over a shop window from `s0` to `s1` along a wall, hung from `z`
    up it and sloping `reach` out over the pavement, with a scalloped valance along its front."""
    stripes = max(3, round((s1 - s0) / 0.32))
    drop, hem = reach * 0.45, 0.3
    a = face.at
    for k in range(stripes):
        t0, t1 = s0 + (s1 - s0) * k / stripes, s0 + (s1 - s0) * (k + 1) / stripes
        tone = colour if k % 2 == 0 else (242, 236, 222)
        p.polygon(
            [a(t0, z), a(t1, z), a(t1, z - drop, reach), a(t0, z - drop, reach)], shade(tone, 1.04)
        )
        p.polygon(
            [
                a(t0, z - drop, reach),
                a(t1, z - drop, reach),
                a(t1, z - drop - hem, reach),
                a(t0, z - drop - hem, reach),
            ],
            face.tone(tone, 0.9),
        )
        mid = (t0 + t1) / 2
        p.polygon(
            [
                a(t0, z - drop - hem, reach),
                a(t1, z - drop - hem, reach),
                a(mid, z - drop - hem - 0.1, reach),
            ],
            face.tone(tone, 0.9),
        )
    end = s1 if face.lit else s0
    p.polygon(
        [a(end, z), a(end, z - drop, reach), a(end, z - drop - hem, reach), a(end, z - 0.08)],
        shade(colour, SHADED * 0.85),
    )


def _shop_window(
    p: Painter, face: Face, s0: float, s1: float, plan: TenementLook, rng: random.Random
) -> None:
    """A shop's display window from `s0` to `s1` along a wall: a panelled stall riser, plate
    glass in a painted frame with goods set out on shelves behind it."""
    _pane(p, face, s0, s1, 0.3, 3.0, plan.shop)
    _pane(p, face, s0 + 0.1, s1 - 0.1, 0.4, 0.75, plan.shop, k=0.8)
    _pane(p, face, s0 + 0.1, s1 - 0.1, 0.85, 2.85, SHOP_GLASS)
    for z in (1.15, 1.75):
        _pane(p, face, s0 + 0.12, s1 - 0.12, z - 0.04, z, (196, 186, 170))
        s = s0 + 0.2
        while s < s1 - 0.3:
            tone = rng.choice(plan.goods)
            tall = rng.uniform(0.18, 0.4)
            wide = rng.uniform(0.12, 0.24)
            _pane(p, face, s, s + wide, z, z + tall, tone)
            s += wide + rng.uniform(0.05, 0.14)
    a = face.at
    p.polygon(
        [a(s0 + 0.1, 2.85), a(s0 + (s1 - s0) * 0.55, 2.85), a(s0 + 0.1, 1.5)],
        face.tone(shade(SHOP_GLASS, 1.45)),
    )
    for s in (s0 + (s1 - s0) / 3, s0 + 2 * (s1 - s0) / 3):
        _rod(p, face, (s, 0.85), (s, 2.85), 0.07, plan.shop)
    _rod(p, face, (s0 + 0.1, 2.4), (s1 - 0.1, 2.4), 0.06, plan.shop)
    _ledge(p, face, s0, s1, 0.82, 0.12, 0.08, shade(plan.shop, 1.2))


def _fascia(
    p: Painter, face: Face, s0: float, s1: float, plan: TenementLook, rng: random.Random
) -> None:
    """The board over a shopfront with the shop's name lettered on it in gold."""
    _pane(p, face, s0 - 0.1, s1 + 0.1, 3.0, 3.6, plan.shop, 0.06)
    _ledge(p, face, s0 - 0.15, s1 + 0.15, 3.68, 0.14, 0.1, shade(plan.shop, 1.15))
    s = s0 + 0.35
    while s < s1 - 0.45:
        wide = rng.uniform(0.1, 0.2)
        _pane(p, face, s, s + wide, 3.16, 3.44, GILT, 0.07)
        s += wide + (0.28 if rng.random() < 0.18 else 0.07)


def _town_window(
    p: Painter,
    face: Face,
    s: float,
    z0: float,
    z1: float,
    wide: float,
    wall: RGB,
    dressing: RGB,
    head: str,
) -> None:
    """A tall window of a town house in a stucco surround with an apron under its sill and a
    `head` over it: a pediment, a cornice on two consoles, a keystone or none."""
    _pane(p, face, s - wide / 2 - 0.05, s + wide / 2 + 0.05, z0 - 0.55, z0 - 0.1, dressing, k=0.92)
    curtain = CURTAINS[round(s * 7 + z0 * 3) % len(CURTAINS)]
    _casement(
        p, face, s, z0, z1, wide, wall, SILL, surround=dressing, bars="cross", curtain=curtain
    )
    top = z1 + 0.16
    if head == "pediment":
        _ledge(p, face, s - wide / 2 - 0.25, s + wide / 2 + 0.25, top + 0.12, 0.14, 0.12, dressing)
        a = face.at
        p.polygon(
            [
                a(s - wide / 2 - 0.25, top + 0.12, 0.08),
                a(s + wide / 2 + 0.25, top + 0.12, 0.08),
                a(s, top + 0.7, 0.08),
            ],
            face.tone(dressing),
        )
        p.polygon(
            [
                a(s - wide / 2 + 0.05, top + 0.2, 0.08),
                a(s + wide / 2 - 0.05, top + 0.2, 0.08),
                a(s, top + 0.55, 0.08),
            ],
            face.tone(dressing, 0.86),
        )
    elif head == "cornice":
        _ledge(p, face, s - wide / 2 - 0.22, s + wide / 2 + 0.22, top + 0.26, 0.16, 0.14, dressing)
        for x in (s - wide / 2 - 0.1, s + wide / 2 + 0.1):
            _pane(p, face, x - 0.07, x + 0.07, top - 0.3, top + 0.12, dressing, 0.06, 0.9)
    elif head == "keystone":
        _pane(p, face, s - 0.12, s + 0.12, top - 0.18, top + 0.18, dressing, 0.04, 1.06)


def _iron_balcony(
    p: Painter, f: Frame, face: Face, s0: float, s1: float, z: float, out: float, dressing: RGB
) -> None:
    """A stone balcony on scrolled consoles with a wrought-iron railing, its bars curled
    along a band at the middle."""
    for x in (s0 + 0.2, s1 - 0.2):
        a = face.at
        p.polygon(
            [
                a(x - 0.08, z - 0.18, out - 0.1),
                a(x + 0.08, z - 0.18, out - 0.1),
                a(x + 0.08, z - 0.75),
                a(x - 0.08, z - 0.75),
            ],
            face.tone(dressing, 0.85),
        )
    _hall(
        p,
        f,
        face.jut(s0, s1, out),
        z - 0.2,
        z,
        face.tone(dressing, 0.95) if face.lit else dressing,
        shade(dressing, 1.05),
    )
    rail = z + 1.0
    x = s0 + 0.06
    while x < s1:
        _rod(p, face, (x, z), (x, rail), 0.035, IRON, out - 0.05)
        x += 0.24
    for zz in (z + 0.12, z + 0.45, z + 0.62, rail):
        _rod(p, face, (s0, zz), (s1, zz), 0.045, IRON, out - 0.05)
    x = s0 + 0.18
    while x < s1 - 0.2:
        _rod(p, face, (x, z + 0.45), (x + 0.12, z + 0.62), 0.035, IRON, out - 0.05)
        _rod(p, face, (x + 0.12, z + 0.45), (x, z + 0.62), 0.035, IRON, out - 0.05)
        x += 0.24
    if face.lit:
        end = Face(f, face.u + s1, face.v - out, False)
        for zz in (z + 0.12, z + 0.45, z + 0.62, rail):
            _rod(p, end, (0, zz), (out, zz), 0.05, IRON)
        x = 0.06
        while x < out:
            _rod(p, end, (x, z), (x, rail), 0.035, IRON)
            x += 0.24


def _hanging_sign(p: Painter, face: Face, s: float, z: float, plan: TenementLook) -> None:
    """A shop's sign hung out over the pavement from a scrolled iron bracket: an oval board in
    the shop's paint inside a gilt rim."""
    m = METRE
    _rod(p, face, (s, z), (s, z + 0.5), 0.07, IRON)
    _bar(p, face.at(s, z + 0.45), face.at(s, z + 0.45, 1.0), 0.06 * m, face.tone(IRON))
    _bar(p, face.at(s, z + 0.05), face.at(s, z + 0.42, 0.7), 0.04 * m, face.tone(IRON))
    x, y = face.at(s, z + 0.1, 0.75)
    p.ellipse(x - 0.36 * m, y - 0.32 * m, x + 0.36 * m, y + 0.32 * m, GILT)
    p.ellipse(x - 0.28 * m, y - 0.25 * m, x + 0.28 * m, y + 0.25 * m, plan.shop)
    p.blob(x - 0.12 * m, y - 0.1 * m, x + 0.12 * m, y + 0.1 * m, plan.goods[0])


def _bracket_lamp(p: Painter, face: Face, s: float, z: float) -> None:
    """A street lamp on a curled iron bracket out from a house's wall, its lantern glazed."""
    m = METRE
    _rod(p, face, (s, z - 0.3), (s, z + 0.4), 0.08, IRON)
    _bar(p, face.at(s, z + 0.35), face.at(s, z + 0.5, 0.9), 0.06 * m, face.tone(IRON))
    _bar(p, face.at(s, z - 0.2), face.at(s, z + 0.4, 0.6), 0.04 * m, face.tone(IRON))
    x, y = face.at(s, z + 0.45, 0.9)
    p.polygon([(x - 0.2 * m, y + 0.05 * m), (x + 0.2 * m, y + 0.05 * m), (x, y - 0.2 * m)], IRON)
    p.polygon(
        [
            (x - 0.17 * m, y + 0.05 * m),
            (x + 0.17 * m, y + 0.05 * m),
            (x + 0.11 * m, y + 0.55 * m),
            (x - 0.11 * m, y + 0.55 * m),
        ],
        (250, 226, 150),
    )
    _bar(p, (x, y + 0.05 * m), (x, y + 0.55 * m), 0.03 * m, IRON)


def _rustication(p: Painter, face: Face, z0: float, z1: float, wall: RGB) -> None:
    """Banded rustication: grooves cut along a wall's ground floor every 0.42 m."""
    z = z0 + 0.42
    while z < z1 - 0.1:
        _rod(p, face, (0, z), (SIDE, z), 0.05, shade(wall, 0.78))
        z += 0.42


def _cornice(p: Painter, f: Frame, lit: Face, side: Face, z: float, colour: RGB) -> None:
    """A deep moulded cornice round the top of a town house's walls: a frieze band, a row of
    modillions and the projecting cornice over them, mitred at its corner."""
    for face in (lit, side):
        _pane(p, face, 0, SIDE, z - 1.0, z - 0.62, colour, k=0.94)
        _ledge(p, face, 0, SIDE, z - 0.62, 0.08, 0.08, colour)
    for face in (lit, side):
        s = 0.25
        while s < SIDE:
            _hall(
                p,
                f,
                face.jut(s - 0.07, s + 0.07, 0.32),
                z - 0.5,
                z - 0.3,
                colour,
                shade(colour, 1.08),
            )
            s += 0.42
    out = 0.5
    _ledge(p, side, -out, SIDE, z, out, 0.3, colour)
    _ledge(p, lit, 0, SIDE + out, z, out, 0.3, colour)
    for face, k in ((lit, 1.0), (side, SHADED)):
        p.glaze(
            [
                face.at(0, z - 0.3),
                face.at(SIDE, z - 0.3),
                face.at(SIDE, z - 0.85),
                face.at(0, z - 0.85),
            ],
            (20, 18, 30),
            0.16 * k,
        )


def _town_walls(
    p: Painter, f: Frame, lit: Face, side: Face, plan: TenementLook, wall: RGB, rng: random.Random
) -> None:
    """The four storeys of a tenement's two street walls: brick or stucco, a rusticated ground
    floor, string courses, quoins up its corner and three axes of windows on every floor, the
    finest on the first floor with a balcony, simpler going up."""
    high = TENEMENT_HIGH
    d = plan.dressing
    for face in (lit, side):
        if plan.brick:
            _brickwork(p, Wall(face, SIDE, high), 3.9, high, wall, rng)
            _pane(p, face, 0, SIDE, 0, 3.9, d, k=0.96)
            _rustication(p, face, 0.3, 3.9, shade(d, 0.96))
        else:
            _rustication(p, face, 0.3, 3.9, wall)
        _pane(p, face, 0, SIDE, 0, 0.3, PLINTH)
        z = 3.9
        while z + 0.5 <= high - 1.0:
            for s0, s1 in ((0, 0.5), (SIDE - 0.5, SIDE)):
                _pane(p, face, s0, s1, z + 0.04, z + 0.46, d, k=0.97)
            z += 0.5
        _ledge(p, face, -0.02, SIDE + 0.02, 4.1, 0.2, 0.28, d)
        _ledge(p, face, 0, SIDE, 7.15, 0.1, 0.12, d)
        _ledge(p, face, 0, SIDE, 10.15, 0.1, 0.12, d)
    for face in (lit, side):
        for k, s in enumerate((1.45, 4.0, 6.55)):
            balcony = face.lit and k == 1
            if balcony:
                _casement(
                    p, face, s, 4.15, 6.5, 1.15, wall, SILL, surround=d, bars="transom", sill=None
                )
                _pane(p, face, s - 0.6, s + 0.6, 6.66, 6.82, d)
            else:
                _town_window(
                    p, face, s, 4.75, 6.5, 1.1, wall, d, "pediment" if k == 1 else "cornice"
                )
            _town_window(p, face, s, 7.75, 9.45, 1.05, wall, d, "cornice" if k == 1 else "keystone")
            _town_window(p, face, s, 10.7, 12.0, 1.0, wall, d, "")


def _shops(
    p: Painter, f: Frame, lit: Face, side: Face, plan: TenementLook, wall: RGB, rng: random.Random
) -> None:
    """A tenement's ground floor: a shop along its front with two display windows under striped
    awnings and a glazed door, its name in gold over them, and round the side a little shop
    and the arched carriage gateway to the yard."""
    for s0, s1 in ((0.45, 3.25), (4.75, 7.55)):
        _shop_window(p, lit, s0, s1, plan, rng)
    _door(p, lit, 4.0, 1.05, 0.3, 2.45, plan.shop, plan.shop, plan.shop, glazed=True)
    _pane(p, lit, 3.42, 4.58, 2.82, 3.0, plan.shop)
    _fascia(p, lit, 0.45, 7.55, plan, rng)
    _steps(p, f, lit, 3.35, 4.65, 0.3, 0.4)
    _shop_window(p, side, 0.45, 2.45, plan, rng)
    _fascia(p, side, 0.45, 2.45, plan, rng)
    arch = [
        side.at(4.1 + 1.05 * math.cos(math.pi * k / 10), 2.4 + 1.05 * math.sin(math.pi * k / 10))
        for k in range(11)
    ]
    p.polygon([side.at(5.15, 0), *arch, side.at(3.05, 0)], side.tone(plan.dressing))
    inner = [
        side.at(4.1 + 0.88 * math.cos(math.pi * k / 10), 2.4 + 0.88 * math.sin(math.pi * k / 10))
        for k in range(11)
    ]
    p.polygon([side.at(4.98, 0), *inner, side.at(3.22, 0)], side.tone((70, 56, 44)))
    p.polygon([side.at(4.88, 0), *inner[1:-1], side.at(3.32, 0)], side.tone((92, 66, 46)))
    _rod(p, side, (4.1, 0.05), (4.1, 3.2), 0.05, (60, 44, 34))
    for z in (0.9, 1.9):
        _rod(p, side, (3.35, z), (4.85, z), 0.05, (60, 44, 34))
    _pane(p, side, 4.02, 4.18, 3.25, 3.5, plan.dressing, 0.05, 1.05)
    _casement(p, side, 6.55, 1.2, 3.0, 1.0, wall, SILL, surround=plan.dressing, sill=SILL)
    for x in (6.2, 6.4, 6.6, 6.8):
        _rod(p, side, (x, 1.3), (x, 2.95), 0.04, IRON, 0.08)
    for s0, s1 in ((0.45, 3.25), (4.75, 7.55)):
        _striped(p, lit, s0 - 0.05, s1 + 0.05, 2.95, 1.05, plan.awning)
    _striped(p, side, 0.4, 2.5, 2.95, 1.0, plan.awning)


def _town_dormer(
    p: Painter, face: Face, s: float, base: float, wall: RGB, plan: TenementLook
) -> None:
    """A dormer of a mansard standing up from its steep lower slope over the cornice: a stucco
    front with a window under a segmental pediment, and a lead-covered hood behind."""
    wide, top = 1.15, base + 1.75
    a = face.at
    hood = [
        a(
            s + (wide / 2 + 0.12) * math.cos(math.pi * k / 8),
            top + 0.35 * math.sin(math.pi * k / 8),
            -0.05,
        )
        for k in range(9)
    ]
    back = [
        a(
            s + (wide / 2 + 0.1) * math.cos(math.pi * k / 8),
            top + 0.25 * math.sin(math.pi * k / 8),
            -0.7,
        )
        for k in range(9)
    ]
    p.polygon(hood + back[::-1], shade(LEAD_GREY, 1.05))
    p.polygon(
        [
            a(s - wide / 2, base, -0.1),
            a(s + wide / 2, base, -0.1),
            a(s + wide / 2, top, -0.1),
            *hood[1:-1],
            a(s - wide / 2, top, -0.1),
        ],
        face.tone(plan.dressing),
    )
    cheek = s + wide / 2 if face.lit else s - wide / 2
    p.polygon(
        [a(cheek, base, -0.1), a(cheek, top, -0.1), a(cheek, top, -0.65)],
        shade(plan.dressing, SHADED if face.lit else 0.96),
    )
    _casement(
        p,
        Face(face.frame, face.u, face.v + 0.1, True)
        if face.lit
        else Face(face.frame, face.u - 0.1, face.v, False),
        s,
        base + 0.2,
        top - 0.08,
        0.72,
        wall,
        SILL,
        bars="cross",
        sill=None,
    )
    p.polygon(
        hood
        + [a(s - wide / 2 - 0.12, top - 0.1, -0.05), a(s + wide / 2 + 0.12, top - 0.1, -0.05)][
            ::-1
        ],
        face.tone(plan.dressing, 1.04),
    )


def _tenement_gable(
    p: Painter, f: Frame, plan: TenementLook, wall: RGB, tiles: RGB, rng: random.Random
) -> Roof:
    """A steep gable roof of red tiles along the tenement's front, with two dormers, a gable
    over its side wall lit by a pair of windows and a round one, and tall chimneys."""
    high, rise = TENEMENT_HIGH, 6.2
    front, back = _gable_slopes(high, rise, 0.55, 0.3, 0.35)
    end = Face(f, SIDE, 0, False)
    zt = high + rise
    _roof_plane(p, f, back, shade(tiles, 0.62), "plain", rng)
    p.polygon([end.at(0, high), end.at(SIDE, high), end.at(SIDE / 2, zt)], end.tone(wall))
    gable = Wall(end, SIDE, high, zt)
    for s in (2.85, 5.15):
        _town_window(p, end, s, 14.0, 15.3, 0.9, wall, plan.dressing, "keystone")
    x, y = end.at(SIDE / 2, 17.0)
    r = 0.42 * METRE
    p.ellipse(x - r * 1.35, y - r * 1.35, x + r * 1.35, y + r * 1.35, end.tone(plan.dressing))
    p.ellipse(x - r, y - r, x + r, y + r, end.tone(WINDOW))
    _verge_shadow(p, gable)
    _strip(p, f, back, 0, 0.3, shade(tiles, 0.62))
    _roof_plane(p, f, front, tiles, "plain", rng)
    _caps(p, f, front, tiles)
    _band(
        p,
        f,
        [front.spot(front.length, 0), front.spot(front.length, front.top[-1][1]), back.spot(0, 0)],
        0.24,
        shade(tiles, 0.45 * SHADED),
    )
    roof = Roof((front, back))
    look = HouseLook(cover="plain", trim=SILL, board=plan.dressing)
    for u in (2.0, 6.0):
        _dormer(p, f, front, Face(f, 0, 0, True), u, look, plan.dressing, tiles, rng, 0.9)
    for u in (0.9, 7.1):
        top = zt + 1.4
        _stack(p, f, roof, (u - 0.45, u + 0.45, 3.65, 4.35), top, BRICK, pots=3)
    return roof


def _mansard(
    p: Painter, f: Frame, plan: TenementLook, wall: RGB, tiles: RGB, rng: random.Random
) -> Roof:
    """A mansard: steep lower slopes of red tiles rising from the cornice on every side, each
    with a dormer over every axis of windows, broken by a lead roll into a low hipped roof
    over them, and brick chimneys through it."""
    base = TENEMENT_HIGH + 0.3
    steep, inset, flat = 3.3, 1.0, 0.42
    brk = base + steep * inset
    lower = ((0.0, 0.0), (inset, inset), (SIDE - inset, inset), (SIDE, 0.0))
    inner = SIDE - 2 * inset
    upper = ((0.0, 0.0), (inner / 2, inner / 2), (inner, 0.0))
    front = Slope((0, 0, base), (1, 0), (0, 1), steep, SIDE, lower)
    right = Slope((SIDE, 0, base), (0, 1), (-1, 0), steep, SIDE, lower)
    top_front = Slope((inset, inset, brk), (1, 0), (0, 1), flat, inner, upper)
    top_right = Slope((SIDE - inset, inset, brk), (0, 1), (-1, 0), flat, inner, upper)
    _roof_plane(p, f, top_front, shade(tiles, 1.1), "plain", rng)
    _roof_plane(p, f, top_right, shade(tiles, 0.92), "plain", rng)
    _caps(p, f, top_front, shade(tiles, 1.05))
    _roof_plane(p, f, front, tiles, "plain", rng)
    _roof_plane(p, f, right, shade(tiles, SHADED), "plain", rng)
    for plane in (front, right):
        _bar(
            p,
            f.spot(plane.spot(inset, inset)),
            f.spot(plane.spot(SIDE - inset, inset)),
            0.16 * METRE,
            LEAD_GREY,
        )
        _bar(
            p,
            f.spot(plane.spot(0, 0)),
            f.spot(plane.spot(inset, inset)),
            0.14 * METRE,
            shade(LEAD_GREY, 0.9),
        )
    lit, side = Face(f, 0, 0, True), Face(f, SIDE, 0, False)
    for face in (lit, side):
        for s in (1.45, 4.0, 6.55):
            _town_dormer(p, face, s, base + 0.15, wall, plan)
    top_back = Slope((SIDE - inset, SIDE - inset, brk), (-1, 0), (0, -1), flat, inner, upper)
    top_left = Slope((inset, SIDE - inset, brk), (0, -1), (1, 0), flat, inner, upper)
    roof = Roof((front, right, top_front, top_right, top_back, top_left))
    for u, v in ((2.2, 4.4), (5.8, 4.4)):
        _stack(p, f, roof, (u - 0.45, u + 0.45, v - 0.3, v + 0.3), brk + 1.9, BRICK, pots=2)
    return roof


def _cylinder_pane(
    p: Painter,
    x: float,
    y: float,
    w: float,
    t0: float,
    t1: float,
    z0: float,
    z1: float,
    colour: RGB,
) -> None:
    """A patch on the face of an upright round thing whose axis stands at (x, y) and whose
    face shows `w` units either side of it, from angle `t0` to `t1` round its front and `z0` to
    `z1` units up it."""
    arc = [t0 + (t1 - t0) * k / 4 for k in range(5)]
    lower = [(x + w * math.cos(t), y + w / 2 * math.sin(t) - z0) for t in arc]
    upper = [(x + w * math.cos(t), y + w / 2 * math.sin(t) - z1) for t in reversed(arc)]
    p.polygon(lower + upper, colour)


def _turret(p: Painter, f: Frame, plan: TenementLook, wall: RGB) -> None:
    """A round turret on the tenement's corner: it rises from a corbel over the shop's corner
    through the three upper floors, a window to every side on each and string courses round
    it, past the cornice to a copper dome ribbed in gilt with a lantern and a gilt spike."""
    m = METRE
    x, y = f.at(SIDE + 0.15, -0.15, 3.0)
    w = math.sqrt(2) * 1.35 * m
    high = TENEMENT_HIGH
    d = plan.dressing
    _turned(p, x, y, [(0, w * 0.2), (0.45 * m, w * 0.6), (1.1 * m, w)], d)
    body = (high - 3.0 + 0.2) * m
    _turned(p, x, y, [(1.1 * m, w), (body, w)], wall)
    for z in (4.1, 7.15, 10.15):
        _turned(p, x, y - (z - 3.0 - 0.14) * m, [(0, w * 1.04), (0.16 * m, w * 1.04)], d)
    for z0, z1 in ((4.7, 6.45), (7.7, 9.4), (10.6, 11.95)):
        for t in (0.55, 1.55, 2.55):
            tone = 1.0 if t > 2 else (0.92 if t > 1 else SHADED)
            _cylinder_pane(
                p, x, y, w, t - 0.32, t + 0.32, (z0 - 3.1) * m, (z1 - 2.9) * m, shade(d, tone)
            )
            _cylinder_pane(
                p, x, y, w, t - 0.24, t + 0.24, (z0 - 3.0) * m, (z1 - 3.0) * m, shade(WINDOW, tone)
            )
            _cylinder_pane(
                p,
                x,
                y,
                w,
                t - 0.24,
                t - 0.02,
                (z1 - 3.4) * m,
                (z1 - 3.0) * m,
                shade(WINDOW, tone * 1.5),
            )
    top = (high - 3.0) * m
    _turned(p, x, y - top + 0.4 * m, [(0, w * 1.12), (0.45 * m, w * 1.12)], d)
    drum = y - top - 0.05 * m
    _turned(p, x, drum, [(0, w * 0.96), (1.0 * m, w * 0.96)], wall)
    for t in (0.6, 1.57, 2.55):
        _cylinder_pane(
            p, x, drum, w * 0.96, t - 0.12, t + 0.12, 0.2 * m, 0.8 * m, shade(WINDOW, 1.1)
        )
    dome = [
        (0, w),
        (0.5 * m, w * 0.97),
        (1.3 * m, w * 0.82),
        (2.1 * m, w * 0.55),
        (2.7 * m, w * 0.25),
        (2.95 * m, 0),
    ]
    base = drum - 1.0 * m
    _turned(p, x, base, dome, COPPER_GREEN)
    for t in (1.0, 1.57, 2.15, 2.7):
        rib = [(x + r * math.cos(t), base + r / 2 * math.sin(t) - h) for h, r in dome]
        for a, b in pairwise(rib):
            _bar(p, a, b, 0.07 * m, GILT)
    lantern = base - 2.8 * m
    _turned(p, x, lantern, [(0, 0.28 * m), (0.6 * m, 0.28 * m), (0.8 * m, 0)], COPPER_GREEN)
    _bar(p, (x, lantern - 0.7 * m), (x, lantern - 2.0 * m), 0.08 * m, GILT)
    p.blob(x - 0.16 * m, lantern - 1.2 * m, x + 0.16 * m, lantern - 0.9 * m, GILT)


def _turret_roof(
    p: Painter, f: Frame, plan: TenementLook, wall: RGB, tiles: RGB, rng: random.Random
) -> Roof:
    """A hipped roof of red tiles behind a round corner turret, with tall chimneys."""
    front, back, right, left = _hip_slopes(TENEMENT_HIGH, 5.2, 0.55, 2.6, 0.35)
    _roof_plane(p, f, back, shade(tiles, 0.62), "plain", rng)
    _roof_plane(p, f, left, shade(tiles, 0.8), "plain", rng)
    _roof_plane(p, f, front, tiles, "plain", rng)
    _roof_plane(p, f, right, shade(tiles, SHADED), "plain", rng)
    _caps(p, f, front, tiles)
    roof = Roof((front, back, right, left))
    look = HouseLook(cover="plain", trim=SILL, board=plan.dressing)
    _dormer(p, f, front, Face(f, 0, 0, True), 2.6, look, plan.dressing, tiles, rng, 0.9)
    for u in (3.0, 5.0):
        _stack(p, f, roof, (u - 0.42, u + 0.42, 4.1, 4.7), TENEMENT_HIGH + 6.4, BRICK, pots=2)
    _turret(p, f, plan, wall)
    return roof


def _volute(
    start: tuple[float, float], end: tuple[float, float], bulge: bool
) -> list[tuple[float, float]]:
    """A quarter round scroll from `start` to `end` (s, z), swelling out if `bulge`."""
    (s0, z0), (s1, z1) = start, end
    steps = [math.pi / 2 * k / 6 for k in range(7)]
    if bulge:
        return [(s0 + (s1 - s0) * (1 - math.cos(t)), z0 + (z1 - z0) * math.sin(t)) for t in steps]
    return [(s0 + (s1 - s0) * math.sin(t), z0 + (z1 - z0) * (1 - math.cos(t))) for t in steps]


def _baroque(
    p: Painter, f: Frame, plan: TenementLook, wall: RGB, tiles: RGB, rng: random.Random
) -> Roof:
    """A gable roof of red tiles running back from the front, with dormers down its side, and
    over the front a baroque gable of two tiers climbing in scrolls between pilasters, with
    stone vases on its shoulders, windows and an oculus, under a pediment and a finial."""
    high = TENEMENT_HIGH
    rise, lift, e = 5.4, 0.35, 0.55
    k = (rise - lift) / (SIDE / 2)
    ze, zt = high + lift - e * k, high + rise
    deep = SIDE / 2 + e
    right = Slope((SIDE + e, 0, ze), (0, 1), (-1, 0), k, SIDE, ((0.0, deep), (SIDE, deep)))
    left = Slope((-e, SIDE, ze), (0, -1), (1, 0), k, SIDE, ((0.0, deep), (SIDE, deep)))
    _roof_plane(p, f, left, shade(tiles, 0.84), "plain", rng)
    _roof_plane(p, f, right, shade(tiles, SHADED), "plain", rng)
    _caps(p, f, right, shade(tiles, SHADED))
    roof = Roof((right, left))
    side = Face(f, SIDE, 0, False)
    look = HouseLook(cover="plain", trim=SILL, board=plan.dressing)
    for v in (2.6, 5.6):
        _dormer(p, f, right, side, v, look, plan.dressing, tiles, rng, 0.9)
    _stack(p, f, roof, (3.6, 4.4, 6.2, 6.8), zt + 1.2, BRICK, pots=2)
    face = Face(f, 0, 0, True)
    d = plan.dressing
    z1 = high + 2.0
    z2 = z1 + 2.2
    apex = z2 + 1.5
    half = _volute((0.3, high), (1.7, z1), True)
    half += [(1.7, z1 + 0.25), (2.05, z1 + 0.25)]
    half += _volute((2.05, z1 + 0.25), (2.75, z2), True)
    half += [(2.75, z2 + 0.2), (2.95, z2 + 0.2), (2.95, z2 + 0.55), (SIDE / 2, apex)]
    outline = [(0.0, high), *half, *[(SIDE - s, z) for s, z in reversed(half)], (SIDE, high)]
    p.polygon([face.at(s, z) for s, z in outline], wall)
    for a, b in pairwise(outline[1:-1]):
        _bar(p, face.at(*a, 0.05), face.at(*b, 0.05), 0.2 * METRE, d)
    for s0 in (1.7, SIDE - 2.05):
        _pane(p, face, s0, s0 + 0.35, high, z1 + 0.25, d)
    for s0 in (2.75, SIDE - 2.95):
        _pane(p, face, s0, s0 + 0.2, z1 + 0.25, z2 + 0.2, d)
    _ledge(p, face, 1.6, SIDE - 1.6, z1 + 0.3, 0.12, 0.14, d)
    _ledge(p, face, 2.65, SIDE - 2.65, z2 + 0.6, 0.12, 0.14, d)
    for s in (2.95, 5.05):
        _town_window(p, face, s, high + 0.45, high + 1.65, 0.85, wall, d, "keystone")
    _town_window(p, face, SIDE / 2, z1 + 0.85, z1 + 1.95, 0.9, wall, d, "")
    x, y = face.at(SIDE / 2, z2 + 1.15)
    r = 0.3 * METRE
    p.ellipse(x - r * 1.4, y - r * 1.4, x + r * 1.4, y + r * 1.4, d)
    p.ellipse(x - r, y - r, x + r, y + r, WINDOW)
    m = METRE
    for s, z in (
        (1.85, z1 + 0.3),
        (SIDE - 1.85, z1 + 0.3),
        (2.85, z2 + 0.6),
        (SIDE - 2.85, z2 + 0.6),
        (SIDE / 2, apex),
    ):
        _hall(p, f, (s - 0.16, s + 0.16, -0.1, 0.22), z, z + 0.32, d, shade(d, 1.04))
        vx, vy = face.at(s, z + 0.55, -0.06)
        p.ellipse(vx - 0.2 * m, vy - 0.2 * m, vx + 0.2 * m, vy + 0.2 * m, shade(d, 0.95))
        p.blob(vx - 0.12 * m, vy - 0.14 * m, vx + 0.02 * m, vy - 0.02 * m, shade(d, 1.06))
    tip = face.at(SIDE / 2, apex + 0.7, 0.08)
    _bar(p, tip, (tip[0], tip[1] - 0.8 * METRE), 0.07 * METRE, GILT)
    return roof


TENEMENT_ROOFS_BY_FORM = {
    "gable": _tenement_gable,
    "mansard": _mansard,
    "turret": _turret_roof,
    "baroque": _baroque,
}


def tenement(wall: RGB, roof: RGB, look: int = 0) -> Sprite:
    """A town tenement of the nineteenth century, 8 by 8 m and four storeys, 13.3 m to its
    cornice: a shop along its ground floor under striped awnings, a carriage gateway to its
    yard, stucco dressings round three axes of windows on every floor, a balcony on the first,
    a deep cornice and a red roof of its own form. `look` picks which of TENEMENT_LOOKS it is
    built to."""
    plan = TENEMENT_LOOKS[look]
    rng = random.Random(look * 131 + 7)
    p = Painter(26, 30, (13, 23))
    f = Frame(-6, 0)
    p.shadow(7.5, 2.6, 4)
    lit, side = _hall(p, f, (0, SIDE, 0, SIDE), 0, TENEMENT_HIGH, wall)
    _town_walls(p, f, lit, side, plan, wall, rng)
    _shops(p, f, lit, side, plan, wall, rng)
    _iron_balcony(p, f, lit, 2.85, 5.15, 4.15, 0.85, plan.dressing)
    spots = [lit.at(3.0 + 0.32 * k, 5.2, 0.74) for k in range(7)]
    _blooms(p, spots, (GERANIUM, PETUNIA, GERANIUM, MARIGOLD)[look], rng)
    if plan.roof == "turret":
        _iron_balcony(p, f, side, 3.2, 4.8, 7.15, 0.7, plan.dressing)
    _hanging_sign(p, side, 0.35, 4.6, plan)
    _bracket_lamp(p, lit, 0.3, 4.7)
    _cornice(p, f, lit, side, TENEMENT_HIGH, plan.dressing)
    _downpipe(p, lit, 0.2, TENEMENT_HIGH - 0.2, 0.3)
    TENEMENT_ROOFS_BY_FORM[plan.roof](p, f, plan, wall, roof, rng)
    return p.sprite()


FLAT_HIGH = 16 / METRE
FLAT_SIDE = 7 / METRE
STOREY = 3.15
BASEMENT = 1.0
STEEL: RGB = (62, 72, 70)
COPING: RGB = (196, 198, 200)
BALCONY_FRONTS: tuple[RGB, ...] = ((214, 134, 54), (226, 186, 70), (90, 140, 176))


def _floors() -> list[float]:
    """How high each of a block's six storeys begins."""
    return [BASEMENT + STOREY * k for k in range(6)]


def _flat_roof(p: Painter, f: Frame, colour: RGB, parapet: float, coping: RGB) -> float:
    """The far parts of a block's flat roof, drawn before its walls hide what they should:
    the coping along its back and left parapets, the roofing felt sunk `parapet` under them,
    and the inner faces of those parapets. Returns how high the felt lies."""
    high, side, t = FLAT_HIGH, FLAT_SIDE, 0.3
    felt = high - parapet
    a = f.at
    p.polygon(
        [a(0, side - t, high), a(side, side - t, high), a(side, side, high), a(0, side, high)],
        shade(coping, 1.05),
    )
    p.polygon(
        [a(0, 0, high), a(t, 0, high), a(t, side, high), a(0, side, high)], shade(coping, 1.05)
    )
    p.polygon(
        [a(t, t, felt), a(side - t, t, felt), a(side - t, side - t, felt), a(t, side - t, felt)],
        colour,
    )
    rng = random.Random(7)
    for _ in range(40):
        u, v = rng.uniform(t, side - 1.2), rng.uniform(t, side - 0.8)
        p.polygon(
            [a(u, v, felt), a(u + 1.0, v, felt), a(u + 1.0, v + 0.6, felt), a(u, v + 0.6, felt)],
            shade(colour, rng.choice((0.92, 0.96, 1.05))),
        )
    p.polygon(
        [
            a(t, side - t, high),
            a(side - t, side - t, high),
            a(side - t, side - t, felt),
            a(t, side - t, felt),
        ],
        shade(coping, 0.86),
    )
    p.polygon(
        [a(t, t, high), a(t, side - t, high), a(t, side - t, felt), a(t, t, felt)],
        shade(coping, 0.7),
    )
    return felt


def _front_coping(p: Painter, f: Frame, coping: RGB) -> None:
    """The coping along the near two parapets of a block's flat roof, lit on top, with its
    edge overhanging the walls."""
    high, side, t = FLAT_HIGH, FLAT_SIDE, 0.3
    a = f.at
    p.polygon(
        [a(-0.06, -0.06, high), a(side + 0.06, -0.06, high), a(side, t, high), a(t, t, high)],
        shade(coping, 1.08),
    )
    p.polygon(
        [
            a(side + 0.06, -0.06, high),
            a(side + 0.06, side, high),
            a(side - t, side, high),
            a(side - t, t, high),
        ],
        shade(coping, 1.02),
    )
    p.polygon(
        [
            a(-0.06, -0.06, high),
            a(side + 0.06, -0.06, high),
            a(side + 0.06, -0.06, high - 0.16),
            a(-0.06, -0.06, high - 0.16),
        ],
        coping,
    )
    p.polygon(
        [
            a(side + 0.06, -0.06, high),
            a(side + 0.06, side, high),
            a(side + 0.06, side, high - 0.16),
            a(side + 0.06, -0.06, high - 0.16),
        ],
        shade(coping, SHADED),
    )


def _aerial(p: Painter, f: Frame, u: float, v: float, z: float) -> None:
    """A television aerial on a mast: a boom with its elements across it."""
    m = METRE
    x, y = f.at(u, v, z)
    _bar(p, (x, y), (x, y - 2.4 * m), 0.06 * m, (90, 92, 96))
    for k, dz in enumerate((2.2, 1.7)):
        half = 0.7 - 0.15 * k
        _bar(p, f.at(u - half, v, z + dz), f.at(u + half, v, z + dz), 0.04 * m, (90, 92, 96))
        for t in (-0.5, -0.17, 0.17, 0.5):
            cx, cy = f.at(u + half * t * 2, v, z + dz)
            _bar(p, (cx, cy - 0.25 * m), (cx, cy + 0.25 * m), 0.03 * m, (110, 112, 116))


def _roof_box(
    p: Painter,
    f: Frame,
    ground: tuple[float, float, float, float],
    z0: float,
    z1: float,
    wall: RGB,
    top: RGB,
) -> tuple[Face, Face]:
    """A plant room or stair housing standing on a flat roof, with a coping round its top."""
    lit, side = _hall(p, f, ground, z0, z1, wall, top)
    u0, u1, v0, v1 = ground
    _ledge(p, lit, -0.05, u1 - u0 + 0.05, z1, 0.06, 0.14, COPING)
    _ledge(p, side, -0.05, v1 - v0, z1, 0.06, 0.14, COPING)
    return lit, side


def _rounded_balcony(
    p: Painter, f: Frame, z: float, start: float, end: float, reach: float, render: RGB
) -> None:
    """A balcony wrapping round a block's front corner on its slab, its solid parapet of render
    running along the lit wall from `start`, round the corner in a quarter circle `reach` out and
    back along the shaded wall to `end`, with a thin steel rail on top."""
    side = FLAT_SIDE
    outline = [(start, -reach), (side, -reach)]
    outline += [
        (side + reach * math.sin(t), -reach * math.cos(t))
        for t in [math.pi / 2 * k / 8 for k in range(1, 9)]
    ]
    outline.append((side + reach, end))
    floor = [(start, 0.0), *outline, (side, end)]
    p.polygon([f.at(u, v, z) for u, v in floor], shade(render, 0.9))
    for (u0, v0), (u1, v1) in pairwise(outline):
        facing = math.atan2(v1 - v0, u1 - u0)
        tone = 1.0 - (1 - SHADED) * min(1.0, max(0.0, facing / (math.pi / 2)))
        p.polygon(
            [
                f.at(u0, v0, z + 1.05),
                f.at(u1, v1, z + 1.05),
                f.at(u1, v1, z - 0.2),
                f.at(u0, v0, z - 0.2),
            ],
            shade(render, tone),
        )
    rail = [f.at(u, v, z + 1.15) for u, v in outline]
    for a, b in pairwise(rail):
        _bar(p, a, b, 0.05 * METRE, STEEL)
    for u, v in outline[::3]:
        _bar(p, f.at(u, v, z + 1.05), f.at(u, v, z + 1.15), 0.04 * METRE, STEEL)


def _ribbon(
    p: Painter, face: Face, s0: float, s1: float, z0: float, z1: float, frame: RGB, wall: RGB
) -> None:
    """A band of steel windows from `s0` to `s1` along a wall, a mullion every 0.9 m and a
    transom over the opening lights."""
    _pane(p, face, s0 - 0.06, s1 + 0.06, z0 - 0.06, z1 + 0.06, shade(wall, 0.6))
    _pane(p, face, s0, s1, z0, z1, frame)
    _pane(p, face, s0 + 0.06, s1 - 0.06, z0 + 0.06, z1 - 0.06, WINDOW)
    a = face.at
    sky = shade(WINDOW, 1.55)
    count = max(1, round((s1 - s0) / 0.9))
    for k in range(count):
        t0 = s0 + (s1 - s0) * k / count
        t1 = s0 + (s1 - s0) * (k + 1) / count
        p.polygon(
            [a(t0 + 0.06, z1 - 0.06), a(t0 + (t1 - t0) * 0.7, z1 - 0.06), a(t0 + 0.06, z1 - 0.7)],
            face.tone(sky),
        )
        if k:
            _rod(p, face, (t0, z0), (t0, z1), 0.07, frame)
    _rod(p, face, (s0, z1 - 0.42), (s1, z1 - 0.42), 0.05, frame)
    _ledge(p, face, s0 - 0.1, s1 + 0.1, z0, 0.12, 0.06, COPING)


def _modern_flats(p: Painter, f: Frame, wall: RGB, rng: random.Random) -> None:
    """A block of flats of the 1930s in white render: bands of steel windows running along its
    floors, balconies with solid parapets wrapping round its front corner in quarter circles, a
    glazed stair tower up its side rising over the roof, an entrance under a thin flat canopy
    beside a round window, and a pergola on its roof terrace."""
    width = FLAT_SIDE
    felt = _flat_roof(p, f, FLAT_ROOF, 1.1, COPING)
    for u in (1.2, 2.6, 4.0):
        _bar(p, f.at(u, 1.2, felt), f.at(u, 1.2, felt + 2.3), 0.12 * METRE, (236, 234, 228))
        _bar(p, f.at(u, 4.2, felt), f.at(u, 4.2, felt + 2.3), 0.12 * METRE, (236, 234, 228))
    for v in (1.2, 2.2, 3.2, 4.2):
        _bar(p, f.at(0.9, v, felt + 2.3), f.at(4.3, v, felt + 2.3), 0.1 * METRE, (236, 234, 228))
    _roof_box(p, f, (1.0, 3.4, 5.6, 8.4), felt, felt + 2.4, wall, shade(wall, 0.9))
    lit, side = _hall(p, f, (0, width, 0, width), 0, FLAT_HIGH, wall)
    for face in (lit, side):
        _pane(p, face, 0, width, 0, BASEMENT, (120, 120, 118))
        _ledge(p, face, 0, width, BASEMENT, 0.08, 0.1, COPING)
    for z in _floors():
        _ribbon(p, lit, 0.6, 5.0, z + 0.95, z + 2.35, STEEL, wall)
        _casement(
            p,
            lit,
            7.4,
            z + 0.1,
            z + 2.35,
            1.6,
            wall,
            STEEL,
            bars="transom",
            sill=None,
            curtain=rng.choice(CURTAINS),
        )
        _ribbon(p, side, 0.6 + 3.4, 6.2, z + 0.95, z + 2.35, STEEL, wall)
        _casement(
            p,
            side,
            1.7,
            z + 0.1,
            z + 2.35,
            1.5,
            wall,
            STEEL,
            bars="transom",
            sill=None,
            curtain=rng.choice(CURTAINS),
        )
    for x in (1.0, 2.6, 4.2):
        _pane(p, lit, x, x + 0.7, 0.3, 0.75, shade(WINDOW, 0.9))
    stair = side.jut(6.6, 8.8, 0.7)
    s_lit, s_side = _hall(p, f, stair, 0, FLAT_HIGH + 2.6, wall, shade(wall, 0.92))
    _pane(p, s_side, 0.5, 1.7, BASEMENT + 1.2, FLAT_HIGH + 1.8, STEEL)
    _pane(p, s_side, 0.58, 1.62, BASEMENT + 1.28, FLAT_HIGH + 1.72, shade(GLASS, 0.95))
    z = BASEMENT + 1.6
    while z < FLAT_HIGH + 1.7:
        _rod(p, s_side, (0.58, z), (1.62, z), 0.04, STEEL)
        z += 0.45
    _rod(p, s_side, (1.1, BASEMENT + 1.28), (1.1, FLAT_HIGH + 1.72), 0.05, STEEL)
    _ledge(p, s_lit, -0.05, 0.75, FLAT_HIGH + 2.6, 0.06, 0.14, COPING)
    _ledge(p, s_side, -0.05, 2.2, FLAT_HIGH + 2.6, 0.06, 0.14, COPING)
    _door(p, side, 5.6, 1.4, BASEMENT, 2.3, wall, (60, 72, 74), STEEL, glazed=True)
    x, y = side.at(4.3, BASEMENT + 1.5)
    r = 0.38 * METRE
    p.ellipse(x - r * 1.25, y - r * 1.25, x + r * 1.25, y + r * 1.25, side.tone(COPING))
    p.ellipse(x - r, y - r, x + r, y + r, side.tone(WINDOW))
    _steps(p, f, side, 4.9, 6.3, BASEMENT, 1.4, COPING)
    canopy = side.jut(4.6, 6.6, 1.5)
    _hall(p, f, canopy, BASEMENT + 2.7, BASEMENT + 2.86, wall, shade(wall, 1.04))
    for k, z in enumerate(_floors()):
        if k % 2:
            spots = [f.at(u, v, z + 1.2) for u, v in ((6.2, -1.0), (6.6, -1.0), (width + 1.0, 2.4))]
            _blooms(p, spots, (GERANIUM, PETUNIA)[k % 4 // 2], rng)
        _rounded_balcony(p, f, z, 5.6, 3.6, 1.25, wall)
    _front_coping(p, f, COPING)
    for face in (lit, side):
        _downpipe(p, face, 0.25 if face.lit else width - 0.25, FLAT_HIGH - 0.4, 0.15)


def _brick_flats(p: Painter, f: Frame, wall: RGB, rng: random.Random) -> None:
    """A block of flats of brick of the 1920s: a ground floor of rusticated stone, brick piers
    running up between its windows, loggias sunk into its middle on every floor, a stair tower
    up its side lit by tall windows half a floor out of step with the rest, an arched stone
    portal, a stone cornice and parapet, and brick chimney stacks on its roof."""
    stone = (220, 210, 188)
    width = FLAT_SIDE
    felt = _flat_roof(p, f, shade(FLAT_ROOF, 0.92), 1.0, stone)
    level = ((0.0, width), (width, width))
    roof = Roof((Slope((0, 0, felt), (1, 0), (0, 1), 0.0, width, level),))
    for u, v in ((2.0, 6.6), (6.8, 6.6), (2.0, 2.8)):
        _stack(p, f, roof, (u - 0.5, u + 0.5, v - 0.35, v + 0.35), felt + 2.2, BRICK, pots=3)
    lit, side = _hall(p, f, (0, width, 0, width), 0, FLAT_HIGH, wall)
    first = _floors()[1]
    for face in (lit, side):
        _brickwork(p, Wall(face, width, FLAT_HIGH), first, FLAT_HIGH, wall, rng)
        _pane(p, face, 0, width, 0, first, stone)
        _rustication(p, face, 0.4, first, stone)
        _pane(p, face, 0, width, 0, 0.4, PLINTH)
        _ledge(p, face, -0.02, width + 0.02, first + 0.1, 0.16, 0.24, stone)
        _pane(p, face, 0, width, FLAT_HIGH - 1.55, FLAT_HIGH - 1.25, stone)
        _ledge(p, face, -0.02, width + 0.02, FLAT_HIGH - 1.0, 0.3, 0.26, stone)
    axes = (1.25, 3.25, 6.1, 8.1)
    for face in (lit, side):
        for z in _floors():
            for s in axes:
                if face.lit and 4.0 < s < 5.5:
                    continue
                if not face.lit and s > 3.5 and s < 6.0:
                    continue
                _casement(
                    p,
                    face,
                    s,
                    z + 0.85,
                    z + 2.4,
                    1.05,
                    wall,
                    SILL,
                    bars="sash",
                    sill=stone,
                    curtain=rng.choice(CURTAINS),
                )
    for z in _floors()[1:]:
        lo, hi = 3.95, 5.4
        _pane(p, lit, lo, hi, z + 0.05, z + 2.65, shade(wall, 0.42))
        _shadow(p, lit, lo, hi, z + 2.0, z + 2.65, 0.3)
        _casement(
            p,
            lit,
            (lo + hi) / 2 - 0.1,
            z + 0.1,
            z + 2.3,
            0.85,
            shade(wall, 0.5),
            SILL,
            bars="transom",
            sill=None,
        )
        _rod(p, lit, (lo, z + 0.05), (lo, z + 2.65), 0.12, shade(wall, 0.7))
        _pane(p, lit, lo - 0.05, hi + 0.05, z, z + 1.0, wall)
        _brickwork(p, Wall(lit.moved(0), hi + 0.05, z + 1.0), z, z + 1.0, wall, rng)
        _ledge(p, lit, lo - 0.1, hi + 0.1, z + 1.08, 0.12, 0.1, stone)
    for s in (1.95, 7.4):
        _hall(p, f, lit.jut(s - 0.22, s + 0.22, 0.16), first + 0.1, FLAT_HIGH - 1.55, wall, None)
    stair = side.jut(3.6, 5.9, 0.9)
    s_lit, s_side = _hall(p, f, stair, 0, FLAT_HIGH + 1.4, wall, shade(stone, 0.95))
    _brickwork(p, Wall(s_side, 2.3, FLAT_HIGH + 1.4), first, FLAT_HIGH + 1.4, wall, rng)
    _brickwork(p, Wall(s_lit, 0.9, FLAT_HIGH + 1.4), first, FLAT_HIGH + 1.4, wall, rng)
    for face, long in ((s_lit, 0.9), (s_side, 2.3)):
        _pane(p, face, 0, long, 0, first, stone)
        _ledge(p, face, -0.02, long + 0.02, first + 0.1, 0.16, 0.24, stone)
        _ledge(p, face, -0.05, long + 0.05, FLAT_HIGH + 1.4, 0.12, 0.2, stone)
    for z in _floors()[1:]:
        _casement(
            p,
            s_side,
            1.15,
            z + 1.7,
            z + 3.0,
            0.55,
            wall,
            SILL,
            bars="transom",
            surround=stone,
            sill=stone,
        )
    arch = [
        s_side.at(1.15 + 0.85 * math.cos(math.pi * k / 10), 2.5 + 0.85 * math.sin(math.pi * k / 10))
        for k in range(11)
    ]
    p.polygon(
        [
            s_side.at(2.15, 0.4),
            s_side.at(2.15, 2.5),
            *arch[1:-1],
            s_side.at(0.15, 2.5),
            s_side.at(0.15, 0.4),
        ],
        s_side.tone(shade(stone, 1.06)),
    )
    inner = [
        s_side.at(1.15 + 0.62 * math.cos(math.pi * k / 10), 2.5 + 0.62 * math.sin(math.pi * k / 10))
        for k in range(11)
    ]
    p.polygon([s_side.at(1.77, 0.4), *inner, s_side.at(0.53, 0.4)], s_side.tone((88, 58, 40)))
    _rod(p, s_side, (1.15, 0.45), (1.15, 2.9), 0.05, (60, 40, 30))
    _steps(p, f, s_side, 0.2, 2.1, 0.4, 0.9, stone)
    _front_coping(p, f, stone)


def _panel_flats(p: Painter, f: Frame, wall: RGB, rng: random.Random) -> None:
    """A block of flats of the 1960s built of concrete panels: the joints of the panels in a
    grid over its walls, windows in strict rows, a column of balconies with coloured fronts up
    its front, a stair core up its side glazed with glass bricks, an entrance under a canopy on
    steel posts, and on its roof a lift room, vent stacks and television aerials."""
    width = FLAT_SIDE
    felt = _flat_roof(p, f, FLAT_ROOF, 0.9, COPING)
    _roof_box(p, f, (3.4, 6.0, 4.0, 6.6), felt, felt + 2.6, wall, shade(wall, 0.88))
    for u, v in ((1.4, 2.0), (1.4, 7.0), (7.6, 7.4)):
        _roof_box(
            p, f, (u - 0.35, u + 0.35, v - 0.35, v + 0.35), felt, felt + 1.3, wall, shade(wall, 0.8)
        )
    for u, v in ((2.2, 5.0), (7.0, 2.2), (5.2, 8.2)):
        _aerial(p, f, u, v, felt)
    lit, side = _hall(p, f, (0, width, 0, width), 0, FLAT_HIGH, wall)
    for face in (lit, side):
        _pane(p, face, 0, width, 0, BASEMENT, shade(wall, 0.72))
        for k in range(1, 3):
            _rod(
                p,
                face,
                (width * k / 3, BASEMENT),
                (width * k / 3, FLAT_HIGH),
                0.05,
                shade(wall, 0.72),
            )
        for z in _floors():
            _rod(p, face, (0, z), (width, z), 0.05, shade(wall, 0.72))
        for _ in range(int(width * 1.6)):
            s = rng.uniform(0.2, width - 0.4)
            z = rng.choice(_floors()) + rng.uniform(0.1, 2.6)
            _pane(
                p,
                face,
                s,
                s + rng.uniform(0.3, 0.9),
                z,
                z + rng.uniform(0.2, 0.6),
                wall,
                k=rng.choice((0.94, 1.05)),
            )
    for z in _floors():
        for face in (lit, side):
            for s in (1.55, 7.8):
                _casement(
                    p,
                    face,
                    s,
                    z + 0.9,
                    z + 2.35,
                    1.5,
                    wall,
                    SILL,
                    bars="transom",
                    sill=COPING,
                    curtain=rng.choice(CURTAINS),
                )
    for x in (1.0, 3.0, 6.5):
        _pane(p, lit, x, x + 0.8, 0.35, 0.75, shade(WINDOW, 0.9))
    core = (3.85, 5.5)
    _pane(p, side, core[0], core[1], BASEMENT + 1.6, FLAT_HIGH - 0.6, shade(wall, 0.9))
    for z in _floors():
        _pane(p, side, core[0] + 0.15, core[1] - 0.15, z + 1.6, z + 2.9, (196, 214, 212))
        for k in range(1, 5):
            x = core[0] + 0.15 + (core[1] - core[0] - 0.3) * k / 5
            _rod(p, side, (x, z + 1.6), (x, z + 2.9), 0.03, (160, 176, 176))
        for zz in (z + 1.92, z + 2.24, z + 2.56):
            _rod(p, side, (core[0] + 0.15, zz), (core[1] - 0.15, zz), 0.03, (160, 176, 176))
    _door(p, side, 4.67, 1.5, 0.35, 2.3, wall, (110, 82, 52), STEEL, glazed=True)
    _steps(p, f, side, 3.7, 5.65, 0.35, 0.8, COPING)
    canopy = side.jut(3.5, 5.85, 1.6)
    for s in (3.65, 5.7):
        _rod(p, side, (s, 0), (s, 2.85), 0.08, STEEL, 1.5)
    _hall(p, f, canopy, 2.85, 3.0, COPING, shade(COPING, 1.05))
    front = BALCONY_FRONTS[0]
    for z in _floors()[1:]:
        lo, hi = 3.2, 6.15
        _casement(p, lit, 3.95, z + 0.1, z + 2.35, 0.9, wall, SILL, bars="transom", sill=None)
        _casement(p, lit, 5.4, z + 0.9, z + 2.35, 1.0, wall, SILL, bars="transom", sill=None)
        _shadow(p, lit, lo, hi, z - 0.6, z - 0.05, 0.22)
        _hall(p, f, lit.jut(lo, hi, 1.25), z - 0.18, z, COPING, shade(COPING, 1.06))
        _pane(p, lit, lo, hi, z, z + 1.05, front, 1.25)
        x = lo + 0.12
        while x < hi - 0.05:
            _rod(p, lit, (x, z + 0.02), (x, z + 1.03), 0.04, shade(front, 1.15), 1.26)
            _rod(p, lit, (x + 0.06, z + 0.02), (x + 0.06, z + 1.03), 0.04, shade(front, 0.82), 1.26)
            x += 0.18
        end = Face(f, hi, -1.25, False)
        _pane(p, end, 0, 1.25, z, z + 1.05, front)
        _rod(p, lit, (lo, z + 1.08), (hi, z + 1.08), 0.06, STEEL, 1.25)
        if rng.random() < 0.5:
            spots = [lit.at(lo + 0.3 + 0.36 * k, z + 1.15, 1.2) for k in range(rng.randint(2, 5))]
            _blooms(p, spots, rng.choice((GERANIUM, PETUNIA, MARIGOLD)), rng)
    _front_coping(p, f, COPING)
    _downpipe(p, lit, 0.25, FLAT_HIGH - 0.3, 0.15)


def flats(wall: RGB, look: int = 0) -> Sprite:
    """A block of flats, 9.3 by 9.3 m and six storeys over a basement, 21.3 m to its parapet,
    under a flat roof of green felt: `look` picks one of the 1930s in white render with corner
    balconies, one of brick of the 1920s with loggias, or one of concrete panels of the 1960s
    with coloured balconies."""
    p = Painter(26, 27, (9, 22))
    f = Frame(-7, 0)
    p.shadow(9, 3, 6)
    rng = random.Random(look * 977 + 5)
    (_modern_flats, _brick_flats, _panel_flats)[look](p, f, wall, rng)
    return p.sprite()


def skyscraper() -> Sprite:
    """A glass tower with a grid of windows picked out in gold: gilt bands every few floors, a
    gilt crown round its top and gilt doors, and an aerial on top."""
    p = Painter(17, 60, (8, 54))
    p.shadow(7, 2.5, reach=8)
    s, height = 6, 44
    top = p.box(0, 0, s, height, GLASS, shade(GLASS, 0.8))
    left, front, right, _ = top
    lit, dark = shade(GLASS, 1.35), shade(GLASS, 0.62)
    for floor in range(2, height - 4, 3):
        p.line([(-s, -floor), (0, s / 2 - floor)], lit)
        p.line([(0, s / 2 - floor), (s, -floor)], dark)
    p.line([(-s / 2, s / 4 - 4), (-s / 2, s / 4 - height)], shade(GLASS, 0.85))
    _bands(p, left, front, right, 0.6, (232, 192, 86), (196, 156, 66))
    for floor in range(8, height - 6, 9):
        p.line([(-s, -floor), (0, s / 2 - floor)], (226, 184, 80))
        p.line([(0, s / 2 - floor), (s, -floor)], (178, 140, 58))
    _patch(p, left, front, (0, 1), (height - 3.6, height), CONCRETE)
    _patch(p, front, right, (0, 1), (height - 3.6, height), shade(CONCRETE, 0.74))
    _patch(p, left, front, (0.12, 0.36), (height - 2.8, height - 1), shade(GLASS, 0.75))
    _patch(p, left, front, (0.42, 0.76), (height - 3.2, height), (214, 172, 72))
    _patch(p, left, front, (0.46, 0.72), (height - 2.8, height), LIT)
    p.line([_on_wall(left, front, 0.59, height - 2.6), _on_wall(left, front, 0.59, height)], DOOR)
    _patch(p, front, right, (0.3, 0.7), (height - 2.8, height - 1), shade(GLASS, 0.6))
    _foot(p, top, height)
    _doorstep(p, left, front, (0.4, 0.78), height, CONCRETE)
    p.box(1.5, -height, 2, 2, (226, 184, 80), shade((226, 184, 80), 1.15))
    p.line([(0, -height - 1), (0, -height - 6)], METAL)
    p.point(0, -height - 7, (230, 60, 50))
    return p.sprite()
