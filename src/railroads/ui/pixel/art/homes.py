"""Houses, tenements, flats and skyscrapers: the homes of a town, built like models on a layout
and measured in metres by the house (parts.METRE). Houses are village and small-town houses of
plaster, brick, timber framing, boards and stone under roofs of blue tiles, slates and sheet;
tenements are town houses of the nineteenth century with shops under awnings and red roofs;
blocks of flats are six storeys of the 1930s to the 1960s under flat green roofs."""

import math
import random
from collections.abc import (
    Callable,
)
from dataclasses import (
    dataclass,
)
from itertools import (
    pairwise,
)

from railroads.ui.pixel.art.painter import (
    BRICK,
    FLAT_ROOF,
    GLASS,
    LEAVES,
    RGB,
    TRUNK,
    WINDOW,
    Painter,
    Point,
    Sprite,
    Top,
    ground_turn,
    shade,
)
from railroads.ui.pixel.art.parts import (
    DOOR,
    LIT,
    METRE,
    SILL,
    _bar,
    _on_wall,
    _turned,
)

STEP: RGB = (206, 200, 188)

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


def _foot(p: Painter, top: Top, height: float) -> None:
    """A dark line of shaded earth where a box's two front walls meet the ground."""
    left, front, right, _ = top
    feet = [_on_wall(left, front, 0, height), _on_wall(front, right, 0, height)]
    feet.append(_on_wall(front, right, 1, height))
    p.line([(x + 0.5, y + 0.5) for x, y in feet], SOIL)


def _outward(a: Point, b: Point, reach: float) -> Point:
    """How far to move over the ground to go `reach` straight out from the wall under the edge
    from `a` to `b`, lit or shaded, `reach` being how far across that takes a wall's corner
    unturned; worked out on the ground, so it holds for a wall turned any way on it, even one
    seen edge on (turned_on_ground)."""
    along_x, along_y = b[0] - a[0], 2 * (b[1] - a[1])
    length = math.hypot(along_x, along_y) or 1.0
    out = reach * math.sqrt(2) / length
    return -along_y * out, along_x * out / 2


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


class Turned(float):
    """A coordinate a Frame gave while models were drawn turned on the ground (turned_on_ground):
    a Frame whose corner stands on such a point turns only round it."""


@dataclass(frozen=True)
class Frame:
    """The ground round a block in metres as it shows on the screen: `u` along its lit wall from
    its left corner, `v` back from that wall and `z` up, its left corner standing at (x, y), and
    the whole of it turned `turn` radians on the ground about that corner, so its walls can run
    along a hex's edges rather than the picture's diagonals (up to 45 degrees either way, the
    same two walls still facing the viewer). While models are drawn turned on the ground
    (turned_on_ground) it turns with them about the sprite's anchor, unless its corner stands on
    a point another frame gave, which already turned."""

    x: float
    y: float
    turn: float = 0.0

    def at(self, u: float, v: float, z: float = 0) -> Point:
        a, b = (u + v) * METRE, (u - v) * METRE
        if self.turn:
            cos, sin = math.cos(self.turn), math.sin(self.turn)
            a, b = a * cos - b * sin, a * sin + b * cos
        degrees = ground_turn()
        if not degrees:
            return self.x + a, self.y + b / 2 - z * METRE
        cos, sin = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
        if isinstance(self.x, Turned) and isinstance(self.y, Turned):
            a, b = a * cos - b * sin, a * sin + b * cos
            return Turned(self.x + a), Turned(self.y + b / 2 - z * METRE)
        a, b = self.x + a, 2 * self.y + b
        return Turned(a * cos - b * sin), Turned((a * sin + b * cos) / 2 - z * METRE)

    def moved(self, u: float, v: float) -> Frame:
        """The same frame with its corner moved to (u, v) on it."""
        return Frame(*self.at(u, v), self.turn)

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
    walls; its corners found by the frame where it turns or lays its ground out its own way."""
    u0, u1, v0, v1 = ground
    if f.turn or ground_turn() or type(f).at is not Frame.at:
        corners = (f.at(u0, v0, z0), f.at(u1, v0, z0), f.at(u1, v1, z0), f.at(u0, v1, z0))
        p.prism(*corners, (z1 - z0) * METRE, wall, top)
    else:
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


# How much redder, greener and bluer than the roof's own colour the slates of a heather roof are,
# as they come out of a quarry of purple slate: plum, violet, blue-grey and the odd green one.
HEATHER: tuple[tuple[float, float, float], ...] = (
    (1.0, 1.0, 1.0),
    (1.1, 0.96, 0.96),
    (0.95, 0.98, 1.1),
    (0.9, 1.06, 1.04),
    (0.94, 1.16, 0.96),
)


def _hued(colour: RGB, by: tuple[float, float, float]) -> RGB:
    """The colour with its red, green and blue each multiplied by `by`."""
    r, g, b = (min(255, round(c * k)) for c, k in zip(colour, by, strict=True))
    return r, g, b


def _tiles_on(
    p: Painter, f: Frame, slope: Slope, colour: RGB, cover: str, rng: random.Random
) -> None:
    """The courses of a roof's covering on a plane of it: rolls of pantiles, courses of plain
    tiles or slates, or the standing seams of sheet metal, each slate or tile a touch lighter or
    darker than the next, as weathering leaves them; heather slates vary in hue too (HEATHER)."""
    across = math.hypot(1, slope.pitch)
    deepest = max(b for _, b in slope.top)
    course = {"pantile": 0.42, "plain": 0.26, "slate": 0.3, "heather": 0.3}.get(cover)
    if course is not None:
        step = course / across
        width = {"pantile": 0.36, "plain": 0.3, "slate": 0.42, "heather": 0.42}[cover]
        spread = {"pantile": 0.06, "plain": 0.08, "slate": 0.07, "heather": 0.1}[cover]
        rows = int(deepest / step)
        for row in range(rows):
            b0, b1 = row * step, (row + 1) * step
            lo, hi = slope.span(b1)
            a = lo + (row % 2) * width / 2
            while a + width <= hi:
                if cover == "heather" or rng.random() < 0.45:
                    tint = shade(colour, 1 + rng.uniform(-spread, spread))
                    if cover == "heather":
                        tint = _hued(tint, rng.choice(HEATHER))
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
        garden=(("path", 4.0, -1.0, 1.4),),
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
        garden=(("pots", 0.6, -0.6),),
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
        garden=(("barrow", 9.4, 1.6),),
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
    HouseLook(
        roof="hip",
        shutters=(70, 100, 140),
        porch="hood",
        flowers=PETUNIA,
        door=(70, 100, 140),
        chimneys=((4.0, 4.0),),
        stack="plaster",
        garden=(("pots", 2.6, -0.55), ("bench", 5.6)),
    ),
    HouseLook(
        facing="brick",
        roof="half_hip",
        cover="plain",
        bars="sash",
        door=(48, 92, 66),
        door_style="fanlight",
        porch="gabled",
        dormers=(4.0,),
        chimneys=((1.2, 4.0),),
        stack="brick",
        dressing=(168, 162, 150),
        garden=(("path", 4.0, -1.0, 1.4),),
    ),
    HouseLook(
        facing="timber",
        roof="front",
        cover="plain",
        trim=(236, 230, 214),
        axes=(1.6, 4.0, 6.4),
        side_door=True,
        door_at=2.3,
        door=(96, 56, 38),
        door_style="planks",
        porch="hood",
        flowers=MARIGOLD,
        chimneys=((4.0, 5.6),),
        stack="plaster",
        dressing=(156, 148, 136),
        garden=(("pots", 0.6, -0.6),),
    ),
    HouseLook(
        facing="stone",
        roof="hip",
        cover="slate",
        storeys="raised",
        trim=(236, 232, 220),
        door=(58, 70, 96),
        door_style="glazed",
        dormers=(4.0,),
        chimneys=((2.7, 4.0), (5.3, 4.0)),
        loft=False,
        dressing=(146, 140, 128),
        garden=(("laundry", 9.4, 0.6, 5.4),),
    ),
    HouseLook(
        facing="boards",
        roof="front",
        cover="seam",
        trim=PICKET,
        surround=PICKET,
        bars="sash",
        axes=(1.6, 4.0, 6.4),
        door=(150, 52, 46),
        door_style="glazed",
        porch="glazed",
        chimneys=((4.0, 5.8),),
        stack="brick",
        dressing=(120, 112, 104),
        garden=(("bed", 0.4, 3.4, -1.4), ("bicycle", 4.55)),
    ),
    HouseLook(
        roof="stepped",
        cover="slate",
        bars="sash",
        quoins=True,
        lamp=True,
        axes=(1.6, 4.0, 6.4),
        door_at=4.0,
        door=(44, 66, 108),
        door_style="fanlight",
        dressing=(200, 194, 180),
        chimneys=((4.0, 6.4),),
        stack="plaster",
        flowers=GERANIUM,
        garden=(("bed", 0.4, 2.6, -1.2), ("bed", 5.4, 7.6, -1.2)),
    ),
)

TENEMENT_HIGH = 10 / METRE

IRON: RGB = (46, 46, 50)

GILT: RGB = (226, 186, 84)

COPPER_GREEN: RGB = (98, 150, 132)

SHOP_GLASS: RGB = (70, 86, 104)

LEAD_GREY: RGB = (120, 128, 134)


VIOLET_MAJOLICA: tuple[RGB, ...] = ((84, 84, 150), (110, 108, 178), (66, 64, 126))
GREEN_MAJOLICA: tuple[RGB, ...] = ((44, 122, 96), (66, 148, 116), (36, 104, 84))


@dataclass(frozen=True)
class TenementLook:
    """How one of the tenements is built: the form of its roof (a gable along its front with
    dormers, a mansard, a hipped roof behind a corner turret or a baroque gable to the front),
    or a house of its own kind (half-timbered under a bougainvillea, Art Nouveau or a Victorian
    corner house of red brick), the stucco or paint of its dressings, whether its walls are of
    brick, the paint of its shop, the stripes of its awnings, the goods in its windows, the
    flowers on its balcony and the glaze of its tiles."""

    roof: str
    dressing: RGB
    shop: RGB
    awning: RGB
    goods: tuple[RGB, ...]
    brick: bool = False
    flower: RGB = GERANIUM
    tiles: tuple[RGB, ...] = VIOLET_MAJOLICA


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
        flower=PETUNIA,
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
        flower=MARIGOLD,
    ),
    TenementLook(
        "timber",
        dressing=(46, 66, 112),
        shop=(46, 66, 112),
        awning=(52, 84, 140),
        goods=((214, 160, 82), (236, 214, 170), (180, 70, 60), (120, 150, 90)),
    ),
    TenementLook(
        "secession",
        dressing=(240, 236, 222),
        shop=(40, 92, 78),
        awning=(124, 62, 98),
        goods=((226, 190, 90), (190, 120, 150), (236, 226, 200), (80, 120, 110)),
        flower=PETUNIA,
    ),
    TenementLook(
        "victorian",
        dressing=(244, 242, 234),
        shop=(30, 58, 48),
        awning=(46, 102, 66),
        goods=((200, 60, 50), (230, 196, 90), (236, 226, 200), (120, 84, 60)),
    ),
    TenementLook(
        "secession",
        dressing=(240, 236, 222),
        shop=(40, 92, 78),
        awning=(124, 62, 98),
        goods=((226, 190, 90), (190, 120, 150), (236, 226, 200), (80, 120, 110)),
        flower=PETUNIA,
        tiles=GREEN_MAJOLICA,
    ),
    TenementLook(
        "mansard",
        dressing=(246, 240, 226),
        shop=(36, 52, 92),
        awning=(214, 170, 52),
        goods=((236, 210, 150), (120, 150, 200), (200, 90, 70)),
        flower=PETUNIA,
    ),
    TenementLook(
        "gable",
        dressing=(232, 222, 196),
        shop=(96, 40, 42),
        awning=(52, 104, 70),
        goods=((180, 130, 70), (230, 220, 190), (90, 60, 40)),
        brick=True,
        flower=MARIGOLD,
    ),
    TenementLook(
        "turret",
        dressing=(244, 238, 222),
        shop=(62, 30, 42),
        awning=(170, 50, 50),
        goods=((214, 180, 96), (236, 230, 214), (120, 60, 90)),
    ),
    TenementLook(
        "victorian",
        dressing=(244, 242, 234),
        shop=(70, 34, 40),
        awning=(150, 40, 46),
        goods=((214, 180, 120), (236, 226, 200), (90, 110, 150)),
        brick=True,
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
    top_back = Slope((SIDE - inset, SIDE - inset, brk), (-1, 0), (0, -1), flat, inner, upper)
    top_left = Slope((inset, SIDE - inset, brk), (0, -1), (1, 0), flat, inner, upper)
    _hall(p, f, (0, SIDE, 0, SIDE), TENEMENT_HIGH - 0.05, base + 0.05, shade(LEAD_GREY, 0.75))
    far = random.Random(31)
    _roof_plane(p, f, top_left, shade(tiles, 1.04), "plain", far)
    _roof_plane(p, f, top_back, shade(tiles, 0.86), "plain", far)
    _caps(p, f, top_back, shade(tiles, 1.0))
    for plane in (top_left, top_back):
        _bar(p, f.spot(plane.spot(0, 0)), f.spot(plane.spot(inner, 0)), 0.16 * METRE, LEAD_GREY)
    _roof_plane(p, f, top_front, shade(tiles, 1.1), "plain", rng)
    _roof_plane(p, f, top_right, shade(tiles, 0.92), "plain", rng)
    _caps(p, f, top_right, shade(tiles, 1.0))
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
    """A town tenement, 8 by 8 m and four storeys, 13.3 m to its cornice, with shops along its
    ground floor: a stuccoed house of the nineteenth century under a roof of its own form, or a
    house of its own kind. `look` picks which of TENEMENT_LOOKS it is built to."""
    plan = TENEMENT_LOOKS[look]
    rng = random.Random(look * 131 + 7)
    p = Painter(26, 30, (13, 23))
    f = Frame(-6, 0)
    p.shadow(7.5, 2.6, 4)
    TENEMENT_HOUSES_BY_FORM.get(plan.roof, _stucco_house)(p, f, plan, wall, roof, rng)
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
    under = high + 0.08
    p.polygon(
        [
            a(t, side - t, under),
            a(side - t, side - t, under),
            a(side - t, side - t, felt),
            a(t, side - t, felt),
        ],
        shade(coping, 0.86),
    )
    p.polygon(
        [a(t, t, under), a(t, side - t, under), a(t, side - t, felt), a(t, t, felt)],
        shade(coping, 0.7),
    )
    p.polygon(
        [a(0, side - t, high), a(side, side - t, high), a(side, side, high), a(0, side, high)],
        shade(coping, 1.05),
    )
    p.polygon(
        [a(0, 0, high), a(t, 0, high), a(t, side, high), a(0, side, high)], shade(coping, 1.05)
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


TOWER_GOLD: RGB = (232, 190, 84)

STAINLESS: RGB = (208, 214, 222)

WARM_LIGHTS: tuple[RGB, ...] = ((244, 204, 120), (236, 176, 96), (250, 222, 150), (214, 150, 86))


@dataclass(frozen=True)
class Round:
    """The outline of a block's plan with rounded corners, walked from its left corner along its
    lit wall, round to its shaded wall and on round its back, as the pieces of it that face the
    viewer: each its two ends (u, v), how bright it shows and how far round the outline it
    starts."""

    pieces: tuple[tuple[tuple[float, float], tuple[float, float], float, float], ...]

    @property
    def length(self) -> float:
        a, b, _, start = self.pieces[-1]
        return start + math.dist(a, b)

    def at(self, along: float, out: float = 0) -> tuple[float, float, float]:
        """The point `along` the seen outline, `out` from it, and how bright it shows there."""
        for a, b, tone, start in self.pieces:
            long = math.dist(a, b)
            if along <= start + long or (a, b, tone, start) == self.pieces[-1]:
                t = min(1.0, max(0.0, (along - start) / (long or 1)))
                nu, nv = (b[1] - a[1]) / (long or 1), -(b[0] - a[0]) / (long or 1)
                return (
                    a[0] + (b[0] - a[0]) * t + nu * out,
                    a[1] + (b[1] - a[1]) * t + nv * out,
                    tone,
                )
        raise ValueError(along)

    def span(self, a0: float, a1: float, out: float = 0) -> list[tuple[float, float, float]]:
        """The points of the seen outline from `a0` to `a1` along it, corners and all."""
        points = [self.at(a0, out)]
        points += [self.at(start, out) for _, _, _, start in self.pieces if a0 < start < a1]
        return [*points, self.at(a1, out)]


def _round(ground: tuple[float, float, float, float], r: float) -> Round:
    """The seen outline of a block on `ground` (u0, u1, v0, v1) with corners rounded `r`."""
    u0, u1, v0, v1 = ground
    outline: list[tuple[float, float]] = []
    for cu, cv, a0 in (
        (u0 + r, v0 + r, math.pi),
        (u1 - r, v0 + r, 1.5 * math.pi),
        (u1 - r, v1 - r, 0.0),
    ):
        outline += [
            (
                cu + r * math.cos(a0 + math.pi / 2 * k / 5),
                cv + r * math.sin(a0 + math.pi / 2 * k / 5),
            )
            for k in range(6)
        ]
    pieces = []
    along = 0.0
    for a, b in pairwise(outline):
        long = math.dist(a, b)
        if long < 1e-6:
            continue
        nu, nv = (b[1] - a[1]) / long, -(b[0] - a[0]) / long
        if nu - nv <= 0.05:
            continue
        turn = math.atan2(nu, -nv)
        tone = 1.0 - (1 - SHADED) * min(1.0, max(-0.2, turn / (math.pi / 2)))
        if turn > math.pi / 2:
            tone = SHADED - 0.1 * (turn - math.pi / 2) / (math.pi / 4)
        pieces.append((a, b, tone, along))
        along += long
    return Round(tuple(pieces))


def _round_band(
    p: Painter,
    f: Frame,
    rnd: Round,
    z0: float,
    z1: float,
    colour: RGB,
    out: float = 0,
    a0: float = 0,
    a1: float | None = None,
) -> None:
    """A band of `colour` round the seen face of a rounded block from `z0` up to `z1`, `out`
    from it, from `a0` to `a1` along it, each piece as bright as it faces the light."""
    end = rnd.length if a1 is None else a1
    points = rnd.span(a0, end, out)
    for (ua, va, tone), (ub, vb, _) in pairwise(points):
        p.polygon(
            [f.at(ua, va, z0), f.at(ub, vb, z0), f.at(ub, vb, z1), f.at(ua, va, z1)],
            shade(colour, tone),
        )


def _round_top(
    p: Painter, f: Frame, ground: tuple[float, float, float, float], r: float, z: float, colour: RGB
) -> None:
    """The flat top of a rounded block."""
    u0, u1, v0, v1 = ground
    outline = []
    for k, (cu, cv) in enumerate(
        ((u0 + r, v0 + r), (u1 - r, v0 + r), (u1 - r, v1 - r), (u0 + r, v1 - r))
    ):
        a0 = math.pi + k * math.pi / 2
        outline += [
            f.at(
                cu + r * math.cos(a0 + math.pi / 2 * j / 5),
                cv + r * math.sin(a0 + math.pi / 2 * j / 5),
                z,
            )
            for j in range(6)
        ]
    p.polygon(outline, colour)


def _planter_tree(p: Painter, f: Frame, u: float, v: float, z: float, rng: random.Random) -> None:
    """A small tree in a square planter on a terrace: a trunk and a round crown of leaves heaped
    in lumps, lit on its top left."""
    m = METRE
    _hall(p, f, (u - 0.4, u + 0.4, v - 0.4, v + 0.4), z, z + 0.6, (176, 170, 160), (90, 72, 52))
    x, y = f.at(u, v, z + 0.6)
    tall = rng.uniform(2.2, 3.0)
    _bar(p, (x, y), (x, y - tall * 0.5 * m), 0.14 * m, TRUNK)
    dark, mid, light = LEAVES[rng.randrange(len(LEAVES))]
    r = rng.uniform(0.9, 1.15)
    cy = y - tall * m
    p.blob(x - r * m, cy - r * 0.9 * m, x + r * m, cy + r * 0.9 * m, dark)
    for dx, dy, k, tone in (
        (-0.3, -0.25, 0.55, mid),
        (0.25, -0.1, 0.5, mid),
        (-0.35, -0.45, 0.3, light),
        (0.05, -0.55, 0.28, light),
    ):
        p.blob(
            x + (dx - k) * r * m,
            cy + (dy - k) * r * m,
            x + (dx + k) * r * m,
            cy + (dy + k) * r * m,
            tone,
        )


def _floor_glass(
    p: Painter, f: Frame, rnd: Round, z0: float, z1: float, bay: float, rng: random.Random
) -> list[float]:
    """A storey of floor-to-ceiling glass round a rounded block, a pane to every `bay`, most
    of them showing the sky and some a warm-lit room or a dim one; returns where the panes
    part."""
    joints = [k * bay for k in range(int(rnd.length / bay) + 1)] + [rnd.length]
    for a, b in pairwise(joints):
        if b - a < 0.2:
            continue
        pick = rng.random()
        if pick < 0.3:
            colour = rng.choice(((236, 196, 128), (226, 176, 112), (240, 214, 156)))
        elif pick < 0.42:
            colour = (92, 86, 84)
        else:
            colour = rng.choice(((82, 100, 122), (98, 118, 142), (88, 108, 128)))
        points = rnd.span(a, b, 0.02)
        lower = [f.at(u, v, z0) for u, v, _ in points]
        upper = [f.at(u, v, z1) for u, v, _ in reversed(points)]
        p.polygon(lower + upper, shade(colour, points[len(points) // 2][2]))
    return joints


def _terraced_tower(p: Painter, rng: random.Random) -> None:
    """A modern tower of flats with rounded corners on a wider podium of shops: floor-to-ceiling
    glass full of warm-lit rooms behind a frame of slim terracotta fins and floor bands, setting
    back twice towards its back, each setback a terrace planted with small trees in planters,
    and gilt on its crown and over its shop doors."""
    f = _centred(14.0, 14.0)
    terracotta = (192, 108, 70)
    podium = (0.0, 14.0, 0.0, 14.0)
    rnd = _round(podium, 2.2)
    _round_band(p, f, rnd, 0, 0.5, (150, 146, 140))
    _round_band(p, f, rnd, 0.5, 4.2, (74, 84, 92))
    joints = [k * 2.4 for k in range(int(rnd.length / 2.4) + 1)]
    for a, b in pairwise(joints):
        _round_band(p, f, rnd, 0.6, 3.6, rng.choice(WARM_LIGHTS), 0.02, a + 0.15, b - 0.15)
        _round_band(
            p,
            f,
            rnd,
            0.6,
            1.4,
            rng.choice(((150, 60, 50), (60, 90, 140), (200, 170, 90), (90, 130, 80))),
            0.03,
            a + 0.4,
            b - 0.4,
        )
    _round_band(p, f, rnd, 4.2, 5.2, terracotta, 0.05)
    s = 0.0
    while s < rnd.length:
        _round_band(p, f, rnd, 4.45, 4.95, TOWER_GOLD, 0.07, s + 0.4, min(s + 1.6, rnd.length))
        s += 2.4
    _round_band(p, f, rnd, 5.1, 6.4, (196, 192, 184), 0.0)
    for a in joints:
        _round_band(p, f, rnd, 0.5, 4.2, (60, 62, 66), 0.04, a, a + 0.12)
    lo, hi = rnd.length * 0.33, rnd.length * 0.33 + 3.0
    _round_band(p, f, rnd, 0.5, 3.8, (250, 226, 160), 0.03, lo, hi)
    for a in (lo, lo + 1.5, hi - 0.1):
        _round_band(p, f, rnd, 0.5, 3.8, TOWER_GOLD, 0.05, a, a + 0.1)
    _round_band(p, f, rnd, 3.8, 4.25, TOWER_GOLD, 1.2, lo - 0.3, hi + 0.3)
    _round_top(p, f, podium, 2.2, 6.4, (170, 176, 160))
    tiers = (
        ((1.4, 11.8, 1.4, 11.8), 6.4, 38.0, 1.9),
        ((1.4, 10.0, 3.2, 11.8), 38.0, 50.6, 1.7),
        ((1.4, 8.2, 5.0, 11.8), 50.6, 60.0, 1.5),
    )
    storey = 3.15
    terraces: list[tuple[tuple[float, float, float, float], float]] = [(podium, 6.4)]
    for ground, z0, z1, r in tiers:
        rnd = _round(ground, r)
        _round_band(p, f, rnd, z0, z1, (90, 60, 48), 0.1)
        z = z0
        while z < z1 - 0.5:
            joints = _floor_glass(p, f, rnd, z + 0.15, z + storey, 1.5, rng)
            _round_band(p, f, rnd, z, z + 0.35, terracotta, 0.12)
            for a in joints:
                _round_band(p, f, rnd, z + 0.35, z + storey, (90, 60, 48), 0.04, a + 0.06, a + 0.16)
                _round_band(p, f, rnd, z + 0.35, z + storey, terracotta, 0.2, a - 0.09, a + 0.09)
            z += storey
        _round_band(p, f, rnd, z1 - 0.2, z1 + 0.9, shade(terracotta, 1.05), 0.12)
        under, at = terraces[-1]
        _terrace(p, f, under, ground, at, rng)
        terraces.append((ground, z1 + 0.9))
        u0, u1, v0, v1 = ground
        roof = (u0 - 0.12, u1 + 0.12, v0 - 0.12, v1 + 0.12)
        _round_top(p, f, roof, r + 0.12, z1 + 0.9, (164, 170, 156))
    ground, z = terraces[-1]
    rnd = _round(ground, 1.5)
    _round_band(p, f, rnd, z - 1.1, z, TOWER_GOLD, 0.14)
    for lift in (-0.75, -0.4):
        _round_band(p, f, rnd, z + lift - 0.05, z + lift, shade(TOWER_GOLD, 0.8), 0.15)
    _round_band(p, f, rnd, z - 0.08, z + 0.04, shade(TOWER_GOLD, 1.18), 0.16)
    _hall(p, f, (2.4, 4.6, 8.6, 10.6), z, z + 2.3, (150, 154, 156), (120, 124, 126))
    for u, v in ((3.0, 6.8), (5.8, 7.2), (6.6, 10.0)):
        _planter_tree(p, f, u, v, z, rng)


def _terrace(
    p: Painter,
    f: Frame,
    under: tuple[float, float, float, float],
    over: tuple[float, float, float, float],
    z: float,
    rng: random.Random,
) -> None:
    """The terrace left on top of a block where the next one sets back from it: a row of small
    trees in planters along its open edges and a glass balustrade."""
    u0, u1, v0, v1 = under
    _, o1, w0, _ = over
    spots = []
    if w0 - v0 > 1.2:
        spots += [
            (u, v0 + (w0 - v0) / 2)
            for u in [u0 + 1.6 + 2.2 * k for k in range(int((u1 - u0 - 2.4) / 2.2))]
        ]
    if u1 - o1 > 1.2:
        spots += [
            (o1 + (u1 - o1) / 2, v)
            for v in [w0 + 1.4 + 2.2 * k for k in range(int((v1 - w0 - 2.0) / 2.2))]
        ]
    for u, v in sorted(spots, key=lambda s: s[0] - s[1]):
        _planter_tree(p, f, u, v, z, rng)


def _deco_tower(p: Painter, rng: random.Random) -> None:
    """An Art Deco tower of the 1930s, the tallest of them: a heavy base of limestone with a
    tall portal of gilt doors under a sunburst, a shaft of darker stone with strong piers and
    recessed strips of small warm-lit windows, eagle gargoyles at the corners where it first
    sets back, and over the setbacks a crown of stacked sunburst arches pierced with triangular
    windows tapering into a slender spire, all floodlit in gold with a glow round it."""
    f = _centred(12.0, 12.0)
    stone, dark_stone = (220, 212, 194), (168, 160, 146)
    lit_gold, deep_gold = (250, 214, 120), (206, 140, 52)
    base = (0.0, 12.0, 0.0, 12.0)
    lit, side = _hall(p, f, base, 0, 10.5, stone, shade(stone, 0.92))
    for face in (lit, side):
        _rustication_on(p, face, 12.0, 0.5, 10.0, stone)
        _pane(p, face, 0, 12.0, 0, 0.5, (150, 144, 134))
        for s in (1.6, 3.4, 8.6, 10.4) if face.lit else (2.2, 4.4, 7.6, 9.8):
            _pane(p, face, s - 0.5, s + 0.5, 1.6, 4.4, (52, 50, 54))
            _pane(p, face, s - 0.42, s + 0.42, 1.7, 4.3, rng.choice(WARM_LIGHTS))
            _pane(p, face, s - 0.5, s + 0.5, 5.6, 8.8, (52, 50, 54))
            _pane(p, face, s - 0.42, s + 0.42, 5.7, 8.7, rng.choice(WARM_LIGHTS))
        _ledge(p, face, -0.05, 12.05, 10.5, 0.3, 0.4, stone)
    _pane(p, lit, 4.2, 7.8, 0.3, 8.4, (120, 112, 100))
    _pane(p, lit, 4.4, 7.6, 0.3, 8.2, (60, 52, 46))
    for s in (4.6, 5.55, 6.5):
        _pane(p, lit, s, s + 0.85, 0.3, 3.8, TOWER_GOLD)
        _pane(p, lit, s + 0.1, s + 0.75, 0.5, 3.6, shade(TOWER_GOLD, 0.72))
        _rod(p, lit, (s + 0.42, 0.5), (s + 0.42, 3.6), 0.05, shade(TOWER_GOLD, 1.15))
    centre = (6.0, 4.0)
    for k in range(9):
        t = math.pi * (k + 0.5) / 9
        _rod(p, lit, centre, (6.0 + 1.55 * math.cos(t), 4.0 + 3.9 * math.sin(t)), 0.08, TOWER_GOLD)
    _steps(p, f, lit, 4.0, 8.0, 0.3, 0.9, (196, 190, 178))
    shaft = (1.2, 10.8, 1.2, 10.8)
    _shaft(p, f, shaft, 10.5, 52.0, dark_stone, rng)
    for u, v in ((10.8, 1.2), (1.2, 1.2), (10.8, 10.8)):
        _gargoyle(p, f, u, v, 52.0)
    floodlit = [((2.0, 10.0, 2.0, 10.0), 52.0, 61.0), ((2.8, 9.2, 2.8, 9.2), 61.0, 68.0)]
    for ground, z0, z1 in floodlit:
        g_lit, g_side = _hall(p, f, ground, z0, z1, lit_gold, shade(lit_gold, 1.04))
        width = ground[1] - ground[0]
        for face in (g_lit, g_side):
            for k in range(5):
                s = width * (k + 0.5) / 5
                _pane(p, face, s - 0.32, s + 0.32, z0 + 0.6, z1 - 0.8, deep_gold)
                z = z0 + 1.6
                while z < z1 - 1.2:
                    _pane(p, face, s - 0.24, s + 0.24, z, z + 1.0, (150, 92, 36))
                    z += 2.4
            _ledge(p, face, -0.05, width + 0.05, z1, 0.15, 0.25, shade(lit_gold, 1.04))
    _crown(p, f, lit_gold, deep_gold)


def _rustication_on(p: Painter, face: Face, long: float, z0: float, z1: float, wall: RGB) -> None:
    """Grooves cut along a stone wall `long` across every 0.6 m from `z0` up to `z1`."""
    z = z0 + 0.6
    while z < z1:
        _rod(p, face, (0, z), (long, z), 0.05, shade(wall, 0.8))
        z += 0.6


def _shaft(
    p: Painter,
    f: Frame,
    ground: tuple[float, float, float, float],
    z0: float,
    z1: float,
    stone: RGB,
    rng: random.Random,
) -> None:
    """The shaft of an Art Deco tower: strong stone piers between recessed strips of windows,
    a window and a dark spandrel to every storey, most of them warm-lit."""
    lit, side = _hall(p, f, ground, z0, z1, stone, shade(stone, 0.9))
    width = ground[1] - ground[0]
    strips = 5
    pier = 0.75
    strip = (width - pier * (strips + 1)) / strips
    for face in (lit, side):
        for k in range(strips):
            s0 = pier + k * (strip + pier)
            _pane(p, face, s0, s0 + strip, z0 + 0.4, z1 - 0.3, (70, 64, 62))
            z = z0 + 0.7
            while z < z1 - 1.2:
                light = rng.choice(WARM_LIGHTS) if rng.random() < 0.7 else (66, 74, 88)
                _pane(p, face, s0 + 0.1, s0 + strip - 0.1, z, z + 2.0, light)
                _rod(p, face, (s0 + strip / 2, z), (s0 + strip / 2, z + 2.0), 0.06, (60, 56, 54))
                _pane(p, face, s0 + 0.05, s0 + strip - 0.05, z + 2.05, z + 3.0, (118, 116, 118))
                z += 3.1
            edge = s0 if face.lit else s0 + strip - 0.12
            _pane(p, face, edge, edge + 0.12, z0 + 0.4, z1 - 0.3, stone, k=0.7)
        _pane(p, face, 0, width, z1 - 0.3, z1, stone, k=1.08)


def _gargoyle(p: Painter, f: Frame, u: float, v: float, z: float) -> None:
    """A stainless steel eagle jutting out from a corner where a tower sets back: a stout neck
    from a ruff of feathers, a head with a hooked gilt beak and a gilt eye."""
    m = METRE
    du = 1.0 if u > 6 else -1.0
    dv = -1.0 if v < 6 else 1.0

    def at(reach: float, lift: float) -> Point:
        return f.at(u + du * reach * 0.75, v + dv * reach * 0.75, z + lift)

    p.polygon([at(0, -1.1), at(0.5, -0.9), at(0.7, -0.2), at(0, 0.1)], shade(STAINLESS, 0.72))
    p.polygon([at(0.3, -0.7), at(1.0, -0.4), at(1.2, 0.2), at(0.5, 0.1)], shade(STAINLESS, 0.92))
    x, y = at(1.25, 0.2)
    p.ellipse(x - 0.32 * m, y - 0.3 * m, x + 0.32 * m, y + 0.22 * m, STAINLESS)
    tip = x + du * 0.6 * m
    p.polygon(
        [(x + du * 0.2 * m, y - 0.18 * m), (tip, y - 0.02 * m), (x + du * 0.4 * m, y + 0.18 * m)],
        TOWER_GOLD,
    )
    p.blob(x - 0.07 * m, y - 0.14 * m, x + 0.07 * m, y - 0.02 * m, (120, 80, 20))


def _crown(p: Painter, f: Frame, lit_gold: RGB, deep_gold: RGB) -> None:
    """A crown of three tiers of sunburst arches, each a little smaller and higher than the
    one below, every arch ringed with triangular windows and rays, over which a slender
    spire of steel and gold tapers away; floodlit in gold with a glow round it."""
    m = METRE
    cu = cv = 6.0
    x, y = f.at(cu, cv, 78.0)
    p.soft([(x - 6.5 * m, y - 12 * m, x + 6.5 * m, y + 9 * m)], (255, 214, 120), 0.32, 2.2 * m)
    p.soft([(x - 3.5 * m, y - 14 * m, x + 3.5 * m, y + 2 * m)], (255, 230, 160), 0.3, 1.4 * m)
    for k, (half, z0) in enumerate(((2.6, 68.0), (2.1, 71.2), (1.6, 74.2))):
        spring = z0 + 1.6 - 0.2 * k
        ground = (cu - half, cu + half, cv - half, cv + half)
        u0, u1, v0, v1 = ground
        apex = f.at(cu, cv, spring + half)
        p.polygon([f.at(u0, v0, spring), f.at(u1, v0, spring), apex], shade(lit_gold, 0.94))
        p.polygon([f.at(u1, v0, spring), f.at(u1, v1, spring), apex], shade(deep_gold, 0.95))
        for face, tone in ((Face(f, u0, v0, True), 1.0), (Face(f, u1, v0, False), SHADED)):
            arc = [
                face.at(
                    half + half * math.cos(math.pi * j / 12),
                    spring + half * math.sin(math.pi * j / 12),
                )
                for j in range(13)
            ]
            p.polygon([face.at(2 * half, z0), *arc, face.at(0, z0)], shade(lit_gold, tone))
            for ring, colour in ((0.94, STAINLESS), (0.72, TOWER_GOLD), (0.46, STAINLESS)):
                rim = [
                    face.at(
                        half + half * ring * math.cos(math.pi * j / 12),
                        spring + half * ring * math.sin(math.pi * j / 12),
                    )
                    for j in range(13)
                ]
                for a, b in pairwise(rim):
                    _bar(p, a, b, 0.09 * m, shade(colour, tone))
            for j in range(1, 8):
                t = math.pi * j / 8
                inner, outer = half * 0.5, half * 0.88
                tip = face.at(half + inner * math.cos(t), spring + inner * math.sin(t))
                left = face.at(
                    half + outer * math.cos(t - 0.13), spring + outer * math.sin(t - 0.13)
                )
                right = face.at(
                    half + outer * math.cos(t + 0.13), spring + outer * math.sin(t + 0.13)
                )
                p.polygon([tip, left, right], shade((96, 58, 26), tone))
            _pane(p, face, 0.1, 2 * half - 0.1, z0, spring - 0.1, deep_gold, k=0.98)
            for j in range(4):
                s = 2 * half * (j + 0.5) / 4
                _pane(p, face, s - 0.12, s + 0.12, z0 + 0.2, spring - 0.3, (110, 64, 24))
    base = f.at(cu, cv, 76.2)
    p.polygon(
        [
            (base[0] - 0.5 * m, base[1]),
            (base[0] + 0.5 * m, base[1]),
            (base[0] + 0.06 * m, base[1] - 15 * m),
            (base[0] - 0.06 * m, base[1] - 15 * m),
        ],
        STAINLESS,
    )
    p.polygon(
        [
            (base[0] + 0.12 * m, base[1]),
            (base[0] + 0.5 * m, base[1]),
            (base[0] + 0.06 * m, base[1] - 15 * m),
        ],
        shade(STAINLESS, 0.82),
    )
    for h in (2.0, 4.5, 7.5):
        w = 0.5 * (1 - h / 15) + 0.08
        _bar(
            p,
            (base[0] - w * m, base[1] - h * m),
            (base[0] + w * m, base[1] - h * m),
            0.12 * m,
            TOWER_GOLD,
        )
    p.blob(
        base[0] - 0.14 * m,
        base[1] - 15.4 * m,
        base[0] + 0.14 * m,
        base[1] - 14.9 * m,
        (255, 236, 160),
    )


def _glass_slab(p: Painter, rng: random.Random) -> None:
    """A slab of glass and steel of the 1960s on slim steel columns: a curtain wall of blue-green
    glass and dark spandrels held by gilt mullions on its long face, a blank end of white marble,
    a lobby of glass lit gold under it and a louvred plant room on its roof."""
    f = _centred(13.6, 7.6)
    long, deep, lobby, top = 13.6, 7.6, 5.0, 58.0
    glass, spandrel, marble = (84, 116, 122), (52, 66, 70), (230, 228, 222)
    gold_glass = (246, 212, 132)
    l_lit, l_side = _hall(p, f, (1.0, long - 1.0, 1.0, deep - 1.0), 0, lobby, gold_glass)
    for face, width in ((l_lit, long - 2.0), (l_side, deep - 2.0)):
        s = 0.0
        while s <= width + 0.01:
            _rod(p, face, (s, 0), (s, lobby), 0.1, TOWER_GOLD)
            s += 1.3
        _rod(p, face, (0, 3.2), (width, 3.2), 0.08, TOWER_GOLD)
    _pane(p, l_lit, 4.6, 7.0, 0, 2.8, (200, 150, 70))
    _rod(p, l_lit, (5.8, 0), (5.8, 2.8), 0.06, TOWER_GOLD)
    _shadow(p, l_lit, 0, long - 2.0, lobby - 1.6, lobby, 0.35)
    _shadow(p, l_side, 0, deep - 2.0, lobby - 1.6, lobby, 0.35)
    for u, v in ((0.5, 0.5), (4.7, 0.5), (8.9, 0.5), (13.1, 0.5), (13.1, 3.8), (13.1, 7.1)):
        _hall(p, f, (u - 0.22, u + 0.22, v - 0.22, v + 0.22), 0, lobby, STAINLESS)
    lit, side = _hall(p, f, (0, long, 0, deep), lobby, top, glass, (172, 170, 164))
    storey = 3.4
    z = lobby
    while z < top - 1.0:
        _pane(p, lit, 0, long, z, z + 0.95, spandrel)
        s = 0.0
        while s < long - 0.1:
            if rng.random() < 0.3:
                _pane(
                    p,
                    lit,
                    s + 0.08,
                    s + 1.28,
                    z + 1.0,
                    z + storey - 0.05,
                    rng.choice(WARM_LIGHTS),
                    k=0.92,
                )
            s += 1.36
        z += storey
    p.glaze(
        [lit.at(0, top - 30), lit.at(0, top - 22), lit.at(long, top - 6), lit.at(long, top - 14)],
        (236, 246, 255),
        0.16,
    )
    p.glaze(
        [lit.at(0, top - 42), lit.at(0, top - 39), lit.at(long, top - 24), lit.at(long, top - 27)],
        (236, 246, 255),
        0.12,
    )
    s = 0.0
    while s <= long + 0.01:
        _rod(p, lit, (s, lobby), (s, top - 0.6), 0.13, shade(TOWER_GOLD, 0.8), 0.04)
        _rod(p, lit, (s - 0.03, lobby), (s - 0.03, top - 0.6), 0.06, shade(TOWER_GOLD, 1.12), 0.06)
        s += 1.36
    _pane(p, side, 0, deep, lobby, top, marble)
    z = lobby + storey
    while z < top - 1.0:
        _rod(p, side, (0, z), (deep, z), 0.03, shade(marble, 0.86))
        z += storey
    for face, width in ((lit, long), (side, deep)):
        _pane(p, face, 0, width, top - 0.6, top, TOWER_GOLD)
        _ledge(p, face, -0.05, width + 0.05, top + 0.05, 0.08, 0.1, shade(TOWER_GOLD, 1.12))
    plant = (2.2, 11.4, 1.6, 6.0)
    r_lit, r_side = _hall(p, f, plant, top, top + 3.4, (98, 100, 104), (130, 132, 134))
    for face, width in ((r_lit, 9.2), (r_side, 4.4)):
        s = 0.2
        while s < width - 0.1:
            _rod(p, face, (s, top + 0.2), (s, top + 3.2), 0.07, (70, 72, 76))
            s += 0.3


def _blue_tower(p: Painter, rng: random.Random) -> None:
    """A slim tower of blue glass of the 1970s, its curtain wall ruled by slim mullions and dark
    spandrels at every floor and girdled in gilt every third floor, the sky and its clouds
    sliding over the glass; a lobby of glass lit warm on stainless columns under a gilt canopy
    with two flags before it, a gilt parapet round its top and a gilt plant room on the roof
    beside a window-cleaning crane, under a mast with a dish and a red light."""
    f = _centred(8.4, 8.4)
    w, lobby, top = 8.4, 6.4, 64.0
    glass, spandrel = (78, 120, 160), (48, 72, 100)
    mullion = (150, 178, 200)
    lit_room = (236, 204, 140)
    l_lit, l_side = _hall(p, f, (0.8, w - 0.8, 0.8, w - 0.8), 0, lobby, lit_room)
    for face in (l_lit, l_side):
        s = 0.0
        while s <= w - 1.6 + 0.01:
            _rod(p, face, (s, 0), (s, lobby), 0.09, shade(STAINLESS, 0.8))
            s += 1.85
        _rod(p, face, (0, 3.3), (w - 1.6, 3.3), 0.07, shade(STAINLESS, 0.8))
        _shadow(p, face, 0, w - 1.6, lobby - 1.4, lobby, 0.4)
    _pane(p, l_lit, 2.3, 4.5, 0, 2.6, TOWER_GOLD)
    _pane(p, l_lit, 2.45, 3.35, 0.1, 2.5, (246, 214, 140))
    _pane(p, l_lit, 3.45, 4.35, 0.1, 2.5, (246, 214, 140))
    for u, v in ((w - 0.4, 0.4), (w / 2, 0.4), (0.4, 0.4), (w - 0.4, w / 2), (w - 0.4, w - 0.4)):
        p.hall(*f.at(u, v), 0.36 * METRE, 0.36 * METRE, lobby * METRE, STAINLESS, STAINLESS)
    lit, side = _hall(p, f, (0, w, 0, w), lobby, top, glass, (70, 74, 80))
    storey, bay = 3.3, 1.5
    for face in (lit, side):
        z, floor = lobby, 0
        while z < top - 2.0:
            _pane(p, face, 0, w, z, z + 0.85, spandrel)
            for k in range(int(w / bay)):
                pick = rng.random()
                if pick < 0.1:
                    colour = rng.choice(WARM_LIGHTS)
                elif pick < 0.17:
                    colour = (172, 184, 194)
                else:
                    continue
                _pane(
                    p,
                    face,
                    k * bay + 0.1,
                    (k + 1) * bay - 0.1,
                    z + 0.9,
                    z + storey - 0.1,
                    colour,
                    k=0.9,
                )
            if floor % 3 == 2:
                _pane(p, face, 0, w, z - 0.15, z + 0.3, TOWER_GOLD)
                _rod(p, face, (0, z + 0.3), (w, z + 0.3), 0.05, shade(TOWER_GOLD, 1.18))
            z += storey
            floor += 1
        for k in range(1, int(w / bay)):
            _rod(p, face, (k * bay, lobby), (k * bay, top - 1.4), 0.07, mullion, 0.03)
    for face, k in ((lit, 0.17), (side, 0.1)):
        a = face.at
        for j in range(6):
            z0 = top - 26 + j * 4
            p.glaze(
                [a(0, z0), a(w, z0), a(w, z0 + 4), a(0, z0 + 4)], (200, 226, 246), 0.03 * (j + 1)
            )
        p.glaze([a(0, 22), a(0, 30), a(w, 44), a(w, 36)], (236, 246, 255), k)
        p.glaze([a(0, 38), a(0, 40.5), a(w, 52.5), a(w, 50)], (236, 246, 255), k * 0.8)
        p.glaze([a(0, 8), a(0, 12), a(w, 19), a(w, 15)], (236, 246, 255), k * 0.6)
    _rod(p, lit, (w, lobby), (w, top), 0.12, shade(mullion, 1.15), 0.04)
    for face in (lit, side):
        _pane(p, face, 0, w, top - 1.4, top, TOWER_GOLD)
        _rod(p, face, (0, top - 1.4), (w, top - 1.4), 0.06, shade(TOWER_GOLD, 0.7))
        _ledge(p, face, -0.05, w + 0.05, top + 0.05, 0.1, 0.12, shade(TOWER_GOLD, 1.12))
    _ledge(p, l_lit, 1.6, 5.2, 3.0, 1.6, 0.25, TOWER_GOLD)
    _steps(p, f, l_lit, 2.1, 4.7, 0.0, 0.6, (196, 196, 194))
    for u, flag in ((1.0, (196, 52, 52)), (6.6, (40, 70, 150))):
        x, y = f.at(u, -1.3)
        _bar(p, (x, y), (x, y - 6.0 * METRE), 0.08 * METRE, STAINLESS)
        p.polygon(
            [
                (x, y - 5.9 * METRE),
                (x + 1.3 * METRE, y - 5.7 * METRE),
                (x + 1.3 * METRE, y - 4.9 * METRE),
                (x, y - 5.1 * METRE),
            ],
            flag,
        )
    crane = (2.4, 3.4, 5.6, 6.6)
    _hall(p, f, crane, top, top + 1.4, (226, 228, 230))
    x0, y0 = f.at(2.9, 6.1, top + 1.4)
    x1, y1 = f.at(2.9, 0.6, top + 2.6)
    _bar(p, (x0, y0), (x0, y0 - 1.6 * METRE), 0.22 * METRE, (226, 228, 230))
    _bar(p, (x0, y0 - 1.6 * METRE), (x1, y1), 0.16 * METRE, (214, 216, 218))
    _bar(p, (x1, y1), (x1, y1 + 1.2 * METRE), 0.04 * METRE, (60, 60, 64))
    plant = (4.0, 7.2, 2.2, 6.2)
    r_lit, r_side = _hall(p, f, plant, top, top + 3.6, TOWER_GOLD, shade(TOWER_GOLD, 0.84))
    for face, width in ((r_lit, 3.2), (r_side, 4.0)):
        s = 0.18
        while s < width - 0.1:
            _rod(p, face, (s, top + 0.3), (s, top + 3.3), 0.08, shade(TOWER_GOLD, 0.7))
            s += 0.32
        _ledge(p, face, -0.05, width + 0.05, top + 3.65, 0.1, 0.15, shade(TOWER_GOLD, 1.15))
    mx, my = f.at(5.6, 4.2, top + 3.6)
    tall = 11.0 * METRE
    _bar(p, (mx, my), (mx, my - tall), 0.26 * METRE, (180, 182, 188))
    for k in range(1, 7):
        y = my - tall * k / 7
        _bar(p, (mx - 0.35 * METRE, y), (mx + 0.35 * METRE, y), 0.06 * METRE, (150, 152, 160))
    dy = my - tall * 0.45
    p.ellipse(
        mx + 0.2 * METRE, dy - 0.9 * METRE, mx + 1.0 * METRE, dy + 0.9 * METRE, (232, 232, 236)
    )
    p.ellipse(
        mx + 0.35 * METRE, dy - 0.7 * METRE, mx + 0.85 * METRE, dy + 0.7 * METRE, (196, 198, 204)
    )
    ty = my - tall
    glow = [
        (
            mx + 1.4 * METRE * math.cos(t / 8 * math.tau),
            ty + 1.4 * METRE * math.sin(t / 8 * math.tau),
        )
        for t in range(8)
    ]
    p.glaze(glow, (255, 80, 60), 0.35)
    p.ellipse(
        mx - 0.45 * METRE, ty - 0.45 * METRE, mx + 0.45 * METRE, ty + 0.45 * METRE, (236, 56, 46)
    )


def _postmodern_tower(p: Painter, rng: random.Random) -> None:
    """A postmodern tower of the 1980s in pink granite banded darker at every floor, punched
    windows round a strip of mirror glass up the middle of each face, a great round-arched
    entrance glazed in gold, and on top a broken pediment with a round notch cut in its peak,
    edged in gilt round a gilt oculus."""
    f = _centred(11.0, 11.0)
    granite, band, mirror = (210, 166, 152), (164, 110, 100), (70, 84, 102)
    width, top = 11.0, 56.0
    lit, side = _hall(p, f, (0, width, 0, width), 0, top, granite)
    storey = 3.3
    for face in (lit, side):
        _pane(p, face, 0, width, 0, 1.0, band)
        z = 13.0
        while z < top - 2.0:
            _pane(p, face, 0, width, z, z + 0.45, band)
            for s in (1.3, 3.0, 8.0, 9.7):
                light = rng.choice(WARM_LIGHTS) if rng.random() < 0.35 else mirror
                _pane(p, face, s - 0.55, s + 0.55, z + 0.95, z + 2.7, shade(granite, 0.7))
                _pane(p, face, s - 0.48, s + 0.48, z + 1.0, z + 2.65, light)
            z += storey
        _pane(p, face, 4.2, 6.8, 13.0, top - 2.2, mirror)
        z = 13.0
        while z < top - 2.5:
            _rod(p, face, (4.2, z), (6.8, z), 0.06, TOWER_GOLD)
            z += storey
        for s in (4.2, 5.5, 6.8):
            _rod(
                p,
                face,
                (s, 13.0),
                (s, top - 2.2),
                0.06,
                TOWER_GOLD if s == 5.5 else shade(mirror, 1.4),
            )
        _pane(p, face, 0, width, 11.6, 13.0, band)
        _pane(p, face, 0, width, top - 1.6, top, band)
    for s in (1.8, 9.2):
        _pane(p, side, s - 1.0, s + 1.0, 1.0, 6.0, (96, 70, 64))
        top_arc = [
            side.at(s + 1.0 * math.cos(math.pi * k / 8), 6.0 + 1.0 * math.sin(math.pi * k / 8))
            for k in range(9)
        ]
        p.polygon(top_arc, side.tone((96, 70, 64)))

    def arch(r: float, z: float) -> list[Point]:
        return [
            lit.at(5.5 + r * math.cos(math.pi * k / 12), z + r * math.sin(math.pi * k / 12))
            for k in range(13)
        ]

    p.polygon([lit.at(7.9, 1.0), *arch(2.4, 8.6), lit.at(3.1, 1.0)], TOWER_GOLD)
    p.polygon([lit.at(7.6, 1.0), *arch(2.1, 8.6), lit.at(3.4, 1.0)], (246, 206, 128))
    for s in (4.45, 5.5, 6.55):
        _rod(p, lit, (s, 1.0), (s, 10.4), 0.07, shade(TOWER_GOLD, 0.8))
    for z in (3.6, 6.2, 8.6):
        _rod(p, lit, (3.4, z), (7.6, z), 0.07, shade(TOWER_GOLD, 0.8))
    _pane(p, lit, 4.6, 6.4, 1.0, 3.4, (150, 104, 50))
    _steps(p, f, lit, 3.0, 8.0, 0.4, 1.1, shade(granite, 1.05))
    rise = 7.0
    k = rise / (width / 2)
    notch, gap = width / 2, 1.7
    deep = notch - gap
    edge = top + k * deep
    _postmodern_groove(p, f, (notch, edge), gap, width, granite)
    right = Slope((width, 0, top), (0, 1), (-1, 0), k, width, ((0.0, deep), (width, deep)))
    _roof_plane(p, f, right, shade(granite, 0.62), "slate", rng)
    _caps(p, f, right, TOWER_GOLD)
    cut = [
        (notch + gap * math.cos(-math.pi * j / 10), edge + gap * math.sin(-math.pi * j / 10))
        for j in range(11)
    ]
    outline = [(0.0, top), (width, top), *cut, (0.0, top)]
    p.polygon([lit.at(s, z) for s, z in outline[:-1]], granite)
    for start, end in (
        ((0.0, top + 0.1), (notch - gap, edge)),
        ((notch + gap, edge), (width, top + 0.1)),
    ):
        _rod(p, lit, start, end, 0.35, TOWER_GOLD, 0.05)
    for a, b in pairwise(cut):
        _rod(p, lit, a, b, 0.3, TOWER_GOLD, 0.05)
    x, y = lit.at(notch, top + 2.4)
    m = METRE
    p.ellipse(x - 1.1 * m, y - 1.1 * m, x + 1.1 * m, y + 1.1 * m, TOWER_GOLD)
    p.ellipse(x - 0.82 * m, y - 0.82 * m, x + 0.82 * m, y + 0.82 * m, (246, 206, 128))
    for face, long in ((lit, width), (side, width)):
        _rod(p, face, (0, top + 0.05), (long, top + 0.05), 0.3, TOWER_GOLD, 0.05)


def _postmodern_groove(
    p: Painter, f: Frame, middle: tuple[float, float], gap: float, long: float, colour: RGB
) -> None:
    """The half-round groove a postmodern tower's broken pediment opens into, `gap` either way
    of `middle` (along the front and up) and `long` back through the roof, with gilt along its
    far rim; the roof this side of it is to be drawn over the half that turns away."""
    u, z = middle
    arc = [
        (u - gap * math.cos(math.pi * j / 16), z - gap * math.sin(math.pi * j / 16))
        for j in range(17)
    ]
    for j, ((u0, z0), (u1, z1)) in enumerate(pairwise(arc)):
        corners = [f.at(u0, 0, z0), f.at(u1, 0, z1), f.at(u1, long, z1), f.at(u0, long, z0)]
        p.polygon(corners, shade(colour, 0.42 + 0.05 * min(j, 8)))
    start, end = f.at(u - gap, 0, z), f.at(u - gap, long, z)
    _bar(p, start, end, 0.34 * METRE, shade(TOWER_GOLD, 0.92))
    _bar(p, (start[0], start[1] - 0.05), (end[0], end[1] - 0.05), 0.12 * METRE, (255, 238, 122))


type Flat = list[tuple[float, float]]

# A cloud reflected in glass: its middle (x, z) and reach (rx, rz) in metres, and how white it is.
type Cloud = tuple[float, float, float, float, float]


def _facing(nu: float, nv: float) -> float:
    """How bright a wall shows whose outward way on the ground is (nu, nv), lit as the lit and
    shaded walls of a block are."""
    turn = math.atan2(nu, -nv)
    if turn > math.pi / 2:
        return SHADED - 0.1 * (turn - math.pi / 2) / (math.pi / 4)
    return 1.0 - (1 - SHADED) * min(1.0, max(-0.2, turn / (math.pi / 2)))


def _cut(poly: Flat, a: tuple[float, float], b: tuple[float, float]) -> Flat:
    """The part of the polygon `poly` lying on the left of the line from `a` to `b`."""
    out: Flat = []

    def side(q: tuple[float, float]) -> float:
        return (b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0])

    for k, q in enumerate(poly):
        r = poly[(k + 1) % len(poly)]
        sq, sr = side(q), side(r)
        if sq >= 0:
            out.append(q)
        if (sq >= 0) != (sr >= 0):
            t = sq / (sq - sr)
            out.append((q[0] + (r[0] - q[0]) * t, q[1] + (r[1] - q[1]) * t))
    return out


def _mix(a: RGB, b: RGB, t: float) -> RGB:
    """`a` blended `t` of the way towards `b`."""
    t = min(1.0, max(0.0, t))
    return (
        round(a[0] + (b[0] - a[0]) * t),
        round(a[1] + (b[1] - a[1]) * t),
        round(a[2] + (b[2] - a[2]) * t),
    )


def _drum(
    p: Painter,
    f: Frame,
    centre: tuple[float, float, float],
    r: float,
    high: float,
    colour: RGB,
    top: RGB | None = None,
) -> None:
    """An upright drum `r` round and `high` tall standing at `centre`, its side lit as it turns
    to the light and its top flat."""
    u, v, z = centre
    steps = 16
    for k in range(steps):
        a = -0.75 * math.pi + math.pi * k / steps
        b = a + math.pi / steps
        ca, sa, cb, sb = math.cos(a), math.sin(a), math.cos(b), math.sin(b)
        tone = _facing(math.cos((a + b) / 2), math.sin((a + b) / 2))
        p.polygon(
            [
                f.at(u + r * ca, v + r * sa, z),
                f.at(u + r * cb, v + r * sb, z),
                f.at(u + r * cb, v + r * sb, z + high),
                f.at(u + r * ca, v + r * sa, z + high),
            ],
            shade(colour, tone),
        )
    ring = [
        f.at(u + r * math.cos(math.tau * k / 24), v + r * math.sin(math.tau * k / 24), z + high)
        for k in range(24)
    ]
    p.polygon(ring, top or shade(colour, 1.08))


def _cloud_cover(clouds: list[Cloud], x: float, z: float) -> float:
    """How much cloud a pane of glass at (x, z) reflects."""
    return sum(
        k * math.exp(-(((x - cx) / rx) ** 2) - ((z - cz) / rz) ** 2) for cx, cz, rx, rz, k in clouds
    )


@dataclass(frozen=True)
class Facet:
    """A tall triangle of a tower's glass: its base from `a` to `b` on the plan `base` up and its
    apex over `c` `apex` up; a point on it lies `s` across from its middle line and `z` up."""

    a: tuple[float, float]
    b: tuple[float, float]
    c: tuple[float, float]
    base: float
    apex: float

    @property
    def half(self) -> float:
        return math.dist(self.a, self.b) / 2

    @property
    def across(self) -> tuple[float, float]:
        """Which way on the ground its base runs, from `a` to `b`."""
        return (self.b[0] - self.a[0]) / (2 * self.half), (self.b[1] - self.a[1]) / (2 * self.half)

    @property
    def outline(self) -> Flat:
        """Its corners (s, z), round it anticlockwise."""
        corners = [(-self.half, self.base), (self.half, self.base), (0.0, self.apex)]
        return corners if self.apex > self.base else corners[::-1]

    @property
    def normal(self) -> tuple[float, float, float]:
        """Which way it faces, out of the tower, as (u, v, z) a metre long."""
        x, y = self.b[0] - self.a[0], self.b[1] - self.a[1]
        q, r, h = self.c[0] - self.a[0], self.c[1] - self.a[1], self.apex - self.base
        n = (y * h, -x * h, x * r - y * q)
        if n[0] * self.across[1] - n[1] * self.across[0] < 0:
            n = (-n[0], -n[1], -n[2])
        long = math.hypot(*n)
        return n[0] / long, n[1] / long, n[2] / long

    def ground(self, s: float, z: float) -> tuple[float, float]:
        """Where on the plan (u, v) the point `s` across and `z` up stands."""
        k = (z - self.base) / (self.apex - self.base)
        mu, mv = (self.a[0] + self.b[0]) / 2, (self.a[1] + self.b[1]) / 2
        du, dv = self.across
        return mu + (self.c[0] - mu) * k + du * s, mv + (self.c[1] - mv) * k + dv * s


def _one_wtc(p: Painter, rng: random.Random) -> None:
    """One World Trade Center: a square podium of glass fins over a lobby glazed floor to
    ceiling, and from it a shaft of blue mirror glass whose square plan turns a quarter round
    as it rises, its corners cut away so its faces are tall triangles, point up and point down
    in turn, an octagon halfway and a square turned on its corner at the top, ruled in fine
    floors and full of the sky and its clouds; a thin parapet ring round the roof and a slender
    white spire girdled with ring platforms and tipped with a gilt beacon."""
    w = 12.0
    f = _centred(w, w)
    podium, roof = 21.0, 105.0
    _wtc_podium(p, f, w, podium, rng)
    tops = _wtc_shaft(p, f, w, podium, roof, rng)
    _wtc_roof(p, f, tops, roof)
    _wtc_spire(p, f, w / 2, roof + 1.6)


def _wtc_podium(p: Painter, f: Frame, w: float, top: float, rng: random.Random) -> None:
    """The podium: a lobby glazed floor to ceiling between stainless mullions, its doors under
    a thin steel canopy, and over it walls of slim upright glass fins, each catching the light
    a little differently."""
    silver = (186, 198, 210)
    lit, side = _hall(p, f, (0, w, 0, w), 0, top, silver, shade(silver, 1.05))
    lobby = 6.2
    for face in (lit, side):
        _pane(p, face, 0, w, 0, 0.35, (128, 126, 124))
        _pane(p, face, 0, w, 0.35, lobby, (240, 222, 180))
        _pane(p, face, 0, w, 4.4, lobby, (214, 196, 158))
        _pane(p, face, 0, w, 0.35, 0.9, (206, 190, 160))
        for k in range(4):
            s = w * (k + 0.5) / 4
            p.glaze(
                [
                    face.at(s - 0.9, 0.35),
                    face.at(s - 0.2, 0.35),
                    face.at(s + 1.1, lobby),
                    face.at(s + 0.4, lobby),
                ],
                (226, 236, 250),
                0.28,
            )
        _shadow(p, face, 0, w, lobby - 1.4, lobby, 0.3)
        s = 0.0
        while s <= w + 0.01:
            _rod(p, face, (s, 0.35), (s, lobby), 0.14, STAINLESS)
            s += w / 8
        _rod(p, face, (0, 3.6), (w, 3.6), 0.1, STAINLESS)
        door = w / 2
        _pane(p, face, door - 1.3, door + 1.3, 0.35, 2.65, (90, 84, 76))
        for d in (door - 1.2, door + 0.05):
            _pane(p, face, d, d + 1.15, 0.35, 2.55, (196, 168, 116))
            _rod(p, face, (d + 0.12, 1.2), (d + 0.12, 1.9), 0.06, STAINLESS)
        _shadow(p, face, door - 2.0, door + 2.0, 2.4, 3.0, 0.22)
        _ledge(p, face, door - 2.0, door + 2.0, 3.0, 1.2, 0.1, (200, 214, 226))
        _pane(p, face, 0, w, lobby, lobby + 0.5, (214, 220, 226))
        fins = 26
        for k in range(fins):
            s0, s1 = w * k / fins, w * (k + 1) / fins
            sheen = rng.uniform(-0.12, 0.12)
            z = lobby + 0.5
            while z < top - 0.5:
                light = 0.35 + 0.45 * (z - lobby) / (top - lobby) + sheen + rng.uniform(-0.06, 0.06)
                _pane(
                    p,
                    face,
                    s0,
                    s1 - 0.12,
                    z,
                    z + 1.95,
                    _mix((112, 138, 166), (222, 230, 238), light),
                )
                _pane(p, face, s1 - 0.12, s1, z, z + 1.95, (96, 112, 130))
                z += 2.0
        _pane(p, face, 0, w, top - 0.5, top, (224, 230, 236))


def _wtc_shaft(
    p: Painter, f: Frame, w: float, z0: float, z1: float, rng: random.Random
) -> list[tuple[float, float]]:
    """The shaft: eight tall triangles of mirror glass between the square at its foot and the
    square turned on its corner at its top, edged in bright steel, each drawn pane by pane a
    floor at a time, as bright as it faces the light and the sky, the clouds sliding over
    them; returns the corners of its top."""
    inset = 0.3
    feet = [(0.0, 0.0), (w, 0.0), (w, w), (0.0, w)]
    tops = [(w / 2, inset), (w - inset, w / 2), (w / 2, w - inset), (inset, w / 2)]
    clouds: list[Cloud] = []
    for _ in range(7):
        cx, cz = rng.uniform(-6, 30), rng.uniform(z0 + 6, z1 + 6)
        clouds += [
            (
                cx + rng.uniform(-5, 5),
                cz + rng.uniform(-4, 4),
                rng.uniform(2.0, 4.5),
                rng.uniform(2.5, 5.0),
                rng.uniform(0.35, 0.7),
            )
            for _ in range(5)
        ]
    edges: list[tuple[Point, Point, float]] = []
    for k in range(4):
        for facet in (
            Facet(feet[k], feet[(k + 1) % 4], tops[k], z0, z1),
            Facet(tops[k - 1], tops[k], feet[k], z1, z0),
        ):
            nu, nv, nz = facet.normal
            if nu - nv + nz <= 0.001:
                continue
            tone = _facing(nu, nv) * (1 + 0.6 * nz)
            _mirror(p, f, facet, z0, z1, tone, clouds, rng)
            corners = [f.at(*facet.ground(s, z), z) for s, z in facet.outline]
            edges += [(a, b, tone) for a, b in pairwise([*corners, corners[0]])]
    for a, b, tone in edges:
        _bar(p, a, b, 0.2 * METRE, shade((224, 234, 244), tone))
    return tops


def _mirror(
    p: Painter,
    f: Frame,
    facet: Facet,
    z0: float,
    z1: float,
    tone: float,
    clouds: list[Cloud],
    rng: random.Random,
) -> None:
    """A facet of mirror glass from `z0` up to `z1`, a dark spandrel and two rows of panes to
    every floor, deep blue below and paler above, the more of the sky the more it turns from
    the light and up to it, the clouds over it where they fall, and a soft streak of sheen."""
    deep, sky, cloud = (36, 74, 140), (108, 158, 214), (230, 238, 246)
    storey, bay = 3.6, 1.5
    nu, nv, nz = facet.normal
    turn = math.atan2(nu, -nv) / (math.pi / 2)
    reflect = 0.62 - 0.6 * turn + 1.5 * nz
    outline = facet.outline

    def spot(s: float, z: float) -> Point:
        return f.at(*facet.ground(s, z), z)

    def clipped(poly: Flat) -> Flat:
        for e0, e1 in pairwise([*outline, outline[0]]):
            poly = _cut(poly, e0, e1)
        return poly

    z = z0
    while z < z1 - 0.01:
        rows = ((z, z + 0.7), (z + 0.7, z + 2.15), (z + 2.15, min(z1, z + storey)))
        for row, (za, zb) in enumerate(rows):
            s = -math.floor(facet.half / bay + 1) * bay
            while s < facet.half:
                sheen = rng.uniform(-0.05, 0.05)
                for j in range(3):
                    sa, sb = s + bay * j / 3, s + bay * (j + 1) / 3
                    pane = clipped([(sa, za), (sb, za), (sb, zb), (sa, zb)])
                    if len(pane) < 3:
                        continue
                    ms = sum(q[0] for q in pane) / len(pane)
                    mz = sum(q[1] for q in pane) / len(pane)
                    colour = _mix(deep, sky, reflect + 0.35 * (mz - z0) / (z1 - z0) + sheen)
                    fluff = _cloud_cover(clouds, spot(ms, mz)[0] / METRE + 11 * turn, mz)
                    colour = _mix(colour, cloud, min(0.85, fluff * (0.3 + reflect)))
                    if row == 0:
                        colour = shade(colour, 0.84)
                    p.polygon([spot(*q) for q in pane], shade(colour, tone))
                s += bay
        z += storey
    lift = rng.uniform(z0 + 10, z1 - 30)
    streak = clipped([(-30.0, lift - 24), (30.0, lift + 24), (30.0, lift + 29), (-30.0, lift - 19)])
    if len(streak) >= 3:
        p.glaze([spot(*q) for q in streak], (240, 246, 255), 0.1 + 0.08 * (1 - turn))


def _wtc_roof(p: Painter, f: Frame, tops: list[tuple[float, float]], roof: float) -> None:
    """The roof inside a thin parapet ring round the turned square at the top of the shaft."""
    rail = 0.7
    p.polygon([f.at(u, v, roof + rail) for u, v in tops], (226, 232, 238))
    cu, cv = sum(u for u, _ in tops) / 4, sum(v for _, v in tops) / 4
    inner = [(u + (cu - u) * 0.06, v + (cv - v) * 0.06) for u, v in tops]
    p.polygon([f.at(u, v, roof + rail) for u, v in inner], (150, 156, 164))
    p.polygon(
        [f.at(u, v, roof + 0.2) for u, v in inner[2:]]
        + [f.at(u, v, roof + rail) for u, v in reversed(inner[2:])],
        (120, 126, 134),
    )
    for k in (3, 0, 1):
        a, b = tops[k], tops[(k + 1) % 4]
        tone = _facing(b[1] - a[1], -(b[0] - a[0]))
        p.polygon(
            [f.at(*a, roof), f.at(*b, roof), f.at(*b, roof + rail), f.at(*a, roof + rail)],
            shade((222, 228, 236), tone),
        )


def _wtc_spire(p: Painter, f: Frame, c: float, foot: float) -> None:
    """The spire: a low white drum and from it a slender white mast of panels girdled with thin
    ring platforms, thinning to a rod under a gilt ring and a gilt beacon in its glow."""
    m = METRE
    _drum(p, f, (c, c, foot - 1.6), 2.6, 1.0, (218, 224, 230))
    _drum(p, f, (c, c, foot - 0.6), 1.7, 1.2, (236, 240, 244), (210, 216, 222))
    mast = 19.0
    x, y = f.at(c, c, foot + 0.6)
    lo, hi = 0.5, 0.2

    def edge(h: float, k: float) -> Point:
        return x + k * (lo + (hi - lo) * h / mast) * m, y - h * m

    p.polygon([edge(0, -1), edge(0, 1), edge(mast, 1), edge(mast, -1)], (240, 242, 246))
    p.polygon([edge(0, 0.15), edge(0, 1), edge(mast, 1), edge(mast, 0.15)], (192, 198, 208))
    p.polygon([edge(0, -1), edge(0, -0.6), edge(mast, -0.6), edge(mast, -1)], (214, 218, 226))
    h = 1.2
    while h < mast - 0.5:
        _bar(p, edge(h, -1), edge(h, 1), 0.06 * m, (160, 166, 176))
        h += 1.2
    for k, z in enumerate((3.4, 7.0, 10.6, 14.2)):
        _drum(p, f, (c, c, foot + z - 0.1), 0.95 - 0.1 * k, 0.12, (150, 156, 164))
        _drum(p, f, (c, c, foot + z), 0.95 - 0.1 * k, 0.16, (236, 238, 242))
    top = foot + 0.6 + mast
    x, y = f.at(c, c, top)
    _bar(p, (x, y), (x, y - 4.2 * m), 0.12 * m, (226, 228, 232))
    _drum(p, f, (c, c, top - 0.3), 0.62, 0.3, TOWER_GOLD, shade(TOWER_GOLD, 1.12))
    y -= 4.2 * m
    p.soft([(x - 2.0 * m, y - 2.0 * m, x + 2.0 * m, y + 2.0 * m)], (255, 214, 120), 0.55, 1.0 * m)
    p.blob(x - 0.32 * m, y - 0.32 * m, x + 0.32 * m, y + 0.32 * m, TOWER_GOLD)
    p.blob(x - 0.18 * m, y - 0.18 * m, x + 0.18 * m, y + 0.18 * m, (255, 240, 180))


def _zlota_44(p: Painter, rng: random.Random) -> None:
    """Złota 44: a tower of glass banded floor by floor, blue and violet with the evening sky
    and glowing warm room by room, whose leading edge leans out as it rises, lit by a red-orange
    rib, and sweeps up past the roof into a sharp sail of glass like a wing, its edge curving
    down to the far corner over a dark crown of fins; the three floors under the wing glow
    gold, and at its foot a lobby glazed floor to ceiling stands under a glass canopy."""
    u1, depth = 11.0, 10.0
    f = _centred(u1, depth)
    lobby, roof, tip = 6.4, 78.0, 95.0
    foot = 1.5

    def prow(z: float) -> float:
        return foot - 5.4 * (max(0.0, z) / tip) ** 2.0

    crest = prow(tip)

    def top(s: float) -> float:
        t = min(1.0, max(0.0, (u1 - s) / (u1 - crest)))
        return roof + (tip - roof) * t**1.2

    lit = Face(f, 0.0, 0.0, True)
    side = Face(f, u1, 0.0, False)
    p.polygon(
        [
            f.at(prow(roof), 0, roof),
            f.at(u1, 0, roof),
            f.at(u1, depth, roof),
            f.at(foot, depth, roof),
        ],
        (66, 70, 96),
    )
    _zlota_crown(p, f, (5.0, 10.4, 3.0, 9.4), roof, roof + 4.5)
    _zlota_lobby(p, lit, side, (prow(0), u1), depth, lobby)
    _zlota_face(p, side, (0.0, depth), lobby, roof, None, None, SHADED, roof, rng)
    _zlota_face(p, lit, (crest, u1), lobby, tip, prow, top, 1.0, roof, rng)
    _rod(p, side, (0, roof - 0.1), (depth, roof - 0.1), 0.2, (150, 150, 190))
    for low, colour, alpha in ((22.0, (255, 196, 160), 0.12), (52.0, (236, 236, 255), 0.1)):
        streak = [(u1, low), (u1, low + 4.0), (crest, low + 16.0), (crest, low + 12.0)]
        streak = _cut(streak, (prow(roof), roof), (prow(lobby), lobby))
        p.glaze([lit.at(*q) for q in streak], colour, alpha)
    rim = [lit.at(u1 + (crest - u1) * k / 30, top(u1 + (crest - u1) * k / 30)) for k in range(31)]
    for a, b in pairwise(rim):
        _bar(p, a, b, 0.26 * METRE, (196, 198, 226))
    edge = [lit.at(prow(z), z) for z in [k * tip / 48 for k in range(49)]]
    m = METRE
    p.soft(
        [(x - 0.9 * m, y - 2.4 * m, x + 0.9 * m, y + 2.4 * m) for x, y in edge[::3]],
        (255, 96, 60),
        0.22,
        0.8 * m,
    )
    for a, b in pairwise(edge):
        _bar(p, a, b, 0.46 * METRE, (164, 44, 36))
    for a, b in pairwise(edge):
        _bar(p, a, b, 0.2 * METRE, (255, 124, 72))


def _zlota_face(
    p: Painter,
    face: Face,
    span: tuple[float, float],
    z0: float,
    z1: float,
    lean: Callable[[float], float] | None,
    top: Callable[[float], float] | None,
    tone: float,
    roof: float,
    rng: random.Random,
) -> None:
    """A face of the tower from `z0` up to `z1` across `span`, cut by its leaning edge and its
    curving top where it has them, banded floor by floor: a pale slab edge and a dark band of
    spandrel glass, then a row of panes, most blue and violet with the evening sky, many
    glowing warm in runs of lit rooms, the three floors under the roof all lit in gold; the
    glass above the roof is the wing's, open to the sky."""
    floors = 22
    storey = (roof - z0) / floors
    bay = 1.1
    s0, s1 = span
    low, high = (34, 48, 116), (128, 124, 188)
    rooms = ((252, 200, 124), (246, 170, 92), (250, 218, 156), (240, 148, 74))
    gold = (252, 206, 112)

    def paint(sa: float, sb: float, za: float, zb: float, colour: RGB) -> None:
        pane = [(sa, za), (sb, za), (sb, zb), (sa, zb)]
        if lean is not None:
            pane = _cut(pane, (lean(zb), zb), (lean(za), za))
        if top is not None and len(pane) >= 3:
            pane = _cut(pane, (sb + 0.01, top(sb + 0.01)), (sa - 0.01, top(sa - 0.01)))
        if len(pane) >= 3:
            p.polygon([face.at(*q) for q in pane], shade(colour, tone))

    z = z0
    while z < z1 - 0.01:
        height = (z - z0) / (z1 - z0)
        runs: list[tuple[float, float, RGB]] = []
        s = s0 + rng.uniform(-3, 1)
        while s < s1:
            run = rng.uniform(2.0, 7.0)
            if rng.random() < 0.45 + 0.35 * math.sin(math.pi * min(1.0, (z - z0) / (roof - z0))):
                runs.append((s, s + run, rng.choice(rooms)))
            s += run + rng.uniform(0.8, 4.0)
        crown = roof - 3 * storey - 0.1 <= z < roof
        edge = lean(z + storey / 2) if lean is not None else s0 - 10
        s = s1
        while s > s0 - bay:
            sa, sb = s - bay, s
            mid = (sa + sb) / 2
            near = mid - edge < 2.4
            sky = _mix(
                low, high, 0.12 + 0.8 * height + (0.12 if near else 0.0) + rng.uniform(-0.03, 0.03)
            )
            paint(sa, sb, z, z + 0.14, (156, 154, 196))
            paint(sa, sb, z + 0.14, z + 0.7, shade(sky, 0.58))
            room = None
            if crown:
                room = gold
            elif z < roof and not near:
                for ra, rb, colour in runs:
                    if ra <= mid < rb:
                        fade = min(mid - ra, rb - mid) / 1.2
                        room = _mix(sky, colour, 0.55 + 0.45 * min(1.0, fade))
            if room is not None:
                paint(sa, sb, z + 0.7, z + 1.8, shade(room, 0.84))
                paint(sa, sb, z + 1.8, z + storey, room)
            else:
                paint(sa, sb, z + 0.7, z + 1.8, shade(sky, 0.88))
                paint(sa, sb, z + 1.8, z + storey, sky)
            paint(sb - 0.07, sb, z + 0.7, z + storey, shade(sky, 0.66))
            s -= bay
        if lean is not None:
            x, y = face.at(edge + 0.45, z + 0.1)
            r = 0.13 * METRE
            p.blob(x - r, y - r, x + r, y + r, (250, 246, 236))
        z += storey


def _zlota_lobby(
    p: Painter, lit: Face, side: Face, span: tuple[float, float], depth: float, high: float
) -> None:
    """The lobby: glass floor to ceiling between slim stainless mullions, lit warm within under
    a dark band of steel, its doors under a cantilevered glass canopy."""
    for face, (s0, s1) in ((lit, span), (side, (0.0, depth))):
        _pane(p, face, s0, s1, 0, high, (240, 218, 172))
        _pane(p, face, s0, s1, 0, 0.3, (110, 108, 112))
        _pane(p, face, s0, s1, 4.2, high - 0.7, (222, 198, 152))
        _pane(p, face, s0, s1, high - 0.7, high, (52, 54, 74))
        p.glaze(
            [
                face.at(s0 + 0.5, 0.3),
                face.at(s0 + 2.0, 0.3),
                face.at(s0 + 4.5, high - 0.7),
                face.at(s0 + 3.0, high - 0.7),
            ],
            (222, 232, 248),
            0.3,
        )
        s = s0
        while s <= s1 + 0.01:
            _rod(p, face, (s, 0.3), (s, high - 0.7), 0.12, STAINLESS)
            s += 1.35
        _rod(p, face, (s0, 4.2), (s1, 4.2), 0.1, STAINLESS)
    _pane(p, lit, 5.0, 7.5, 0.3, 2.6, (80, 72, 64))
    for d in (5.1, 6.3):
        _pane(p, lit, d, d + 1.1, 0.3, 2.5, (200, 164, 108))
        _rod(p, lit, (d + 0.95, 1.1), (d + 0.95, 1.8), 0.06, STAINLESS)
    _shadow(p, lit, 3.8, 8.8, 2.3, 3.2, 0.25)
    _ledge(p, lit, 3.6, 9.0, 3.3, 2.0, 0.1, (190, 210, 224))


def _zlota_crown(
    p: Painter, f: Frame, ground: tuple[float, float, float, float], z0: float, z1: float
) -> None:
    """The crown behind the wing: a box of dark glass ruled by pale upright fins."""
    dark = (40, 46, 82)
    lit, side = _hall(p, f, ground, z0, z1, dark, (52, 56, 86))
    u0, u1, v0, v1 = ground
    for face, long in ((lit, u1 - u0), (side, v1 - v0)):
        s = 0.3
        while s < long:
            _rod(p, face, (s, z0), (s, z1 - 0.3), 0.12, (98, 106, 150))
            s += 0.6
        _pane(p, face, 0, long, z1 - 0.3, z1, (120, 124, 164))


BURJ_MID = 7.5

BURJ_TURN = math.radians(105)

BURJ_STOREY = 3.0

BURJ_FOOT = 4.2

BURJ_BODY = 112.0

BURJ_SILVER: RGB = (180, 194, 212)

BURJ_SKY: RGB = (64, 78, 106)

EVENING_SUN: RGB = (244, 198, 124)

SANDSTONE: RGB = (224, 210, 182)


def _burj_at(f: Frame, a: float, b: float, z: float) -> Point:
    """Where a point of the Burj Khalifa's plan shows: `a` metres right of its middle across
    the screen, `b` towards the viewer and `z` up."""
    root = math.sqrt(0.5)
    return f.at(BURJ_MID + (a + b) * root, BURJ_MID + (a - b) * root, z)


def _evening_sun(turn: float) -> float:
    """How much of the low evening sun, standing to the viewer's left, falls on a wall looking
    `turn` degrees round from the right towards the viewer: 0 turned away, 1 full on."""
    return min(1.0, max(0.0, (turn - 15) / 120))


@dataclass(frozen=True)
class Flank:
    """One flat face of a block of the Burj Khalifa in plan, from `start` to `end` (a, b) as its
    outline is walked round: a side of wing `wing`, the valley at the start of its "right" side
    and at the end of its "left" one, or a piece of its round "nose"."""

    start: tuple[float, float]
    end: tuple[float, float]
    part: str
    wing: int

    @property
    def long(self) -> float:
        return math.dist(self.start, self.end)

    @property
    def facing(self) -> float:
        """How far the face turns towards the viewer, from 0 edge on to 1 straight at them."""
        return -(self.end[0] - self.start[0]) / (self.long or 1)

    @property
    def turn(self) -> float:
        """Which way the face looks, in degrees round from the right towards the viewer."""
        (a0, b0), (a1, b1) = self.start, self.end
        return math.degrees(math.atan2(-(a1 - a0), b1 - b0))

    def at(self, t: float, out: float = 0) -> tuple[float, float]:
        """The point `t` of the way along the face, `out` metres out from it."""
        (a0, b0), (a1, b1) = self.start, self.end
        long = self.long or 1
        return (
            a0 + (a1 - a0) * t + (b1 - b0) / long * out,
            b0 + (b1 - b0) * t - (a1 - a0) / long * out,
        )


def _y_plan(reach: tuple[float, float, float], wide: float) -> list[Flank]:
    """The outline of a Y of three wings `wide` round a hexagonal core, each reaching its
    `reach` from the middle to its rounded end, walked round from the valley before the first
    wing: each wing's right side, the eight faces of its round end and its left side."""
    corners: list[tuple[tuple[float, float], str, int]] = []
    valley = wide / math.sqrt(3)
    for k, long in enumerate(reach):
        t = BURJ_TURN + k * 2 * math.pi / 3
        tip = max(valley / 2, long - wide / 2)
        corners.append(
            ((valley * math.cos(t - math.pi / 3), valley * math.sin(t - math.pi / 3)), "right", k)
        )
        for j in range(9):
            turn = t - math.pi / 2 + math.pi * j / 8
            point = (
                tip * math.cos(t) + wide / 2 * math.cos(turn),
                tip * math.sin(t) + wide / 2 * math.sin(turn),
            )
            corners.append((point, "nose" if j < 8 else "left", k))
    return [
        Flank(a, b, part, wing) for (a, part, wing), (b, _, _) in pairwise([*corners, corners[0]])
    ]


def _in_front(e: Flank, g: Flank) -> bool:
    """Whether face `e` stands in front of face `g` where they overlap across the screen."""
    lo = max(min(e.start[0], e.end[0]), min(g.start[0], g.end[0]))
    hi = min(max(e.start[0], e.end[0]), max(g.start[0], g.end[0]))
    if hi - lo < 1e-4:
        return False
    mid = (lo + hi) / 2

    def depth(w: Flank) -> float:
        (a0, b0), (a1, b1) = w.start, w.end
        return b0 + (b1 - b0) * (mid - a0) / ((a1 - a0) or 1e-9)

    return depth(e) > depth(g) + 1e-6


def _seen_flanks(flanks: list[Flank]) -> list[Flank]:
    """The faces turned towards the viewer, from the furthest to the nearest."""
    left = [e for e in flanks if e.facing > 0.02]
    order: list[Flank] = []
    while left:
        e = next(
            (e for e in left if not any(g is not e and _in_front(e, g) for g in left)),
            min(left, key=lambda w: w.start[1] + w.end[1]),
        )
        order.append(e)
        left.remove(e)
    return order


def _flank_patch(
    p: Painter,
    f: Frame,
    e: Flank,
    t0: float,
    t1: float,
    z0: float,
    z1: float,
    colour: RGB,
    out: float = 0,
) -> None:
    """A patch of `colour` on face `e` from `t0` to `t1` of the way along it and `z0` to `z1`
    up it, `out` metres out from it."""
    (a0, b0), (a1, b1) = e.at(t0, out), e.at(t1, out)
    p.polygon(
        [
            _burj_at(f, a0, b0, z0),
            _burj_at(f, a1, b1, z0),
            _burj_at(f, a1, b1, z1),
            _burj_at(f, a0, b0, z1),
        ],
        colour,
    )


def _burj_glass(e: Flank, z: float) -> RGB:
    """The silver-blue mirror glass of face `e` as it shows `z` up: deep blue where it turns
    from the sun, the blue sky where it faces the viewer, silver where the sun falls on it
    turning gold the higher the evening sun catches it, and a glint where the sun's reflection
    meets the eye."""
    sun = _evening_sun(e.turn)
    high = z / BURJ_BODY
    lit = _mix(BURJ_SILVER, EVENING_SUN, 0.12 + 0.78 * high**1.2)
    shaded = _mix(BURJ_SKY, (84, 102, 136), high)
    sky = _mix((110, 136, 174), (136, 158, 192), high)
    colour = _mix(shaded, sky, sun * 2) if sun < 0.5 else _mix(sky, lit, sun * 2 - 1)
    return shade(colour, 1 + 0.08 * math.exp(-(((e.turn - 110) / 10) ** 2)))


def _burj_fins(e: Flank) -> list[float]:
    """Where along face `e` (0 to 1) its stainless steel fins stand: every 1.3 m out from the
    valley up a wing's side, so they line up from block to block, and at every joint of its
    round end."""
    if e.part == "nose":
        return [0.0, 1.0]
    places = []
    d = 0.65
    while d < e.long - 0.3:
        places.append(d / e.long if e.part == "right" else 1 - d / e.long)
        d += 1.3
    return [*places, 1.0 if e.part == "right" else 0.0]


def _fin_steel(e: Flank, z: float) -> RGB:
    """The stainless steel of a fin on face `e` `z` up, brighter than the glass round it, the
    brightest where the sun catches it."""
    return _mix(_burj_glass(e, z), (255, 250, 238), 0.16 + 0.4 * _evening_sun(e.turn))


def _burj_wall(
    p: Painter, f: Frame, e: Flank, z0: float, z1: float, plant: set[int], rng: random.Random
) -> None:
    """A wall of the Burj Khalifa from `z0` up to `z1`: mirror glass a pane at a time between its
    fins, each upright row of panes mirroring the sky a little differently up its height, a
    fine line at every floor, the storeys numbered in `plant` louvred plant floors, and
    stainless steel fins up it catching the sun, each casting a thin shadow to its right."""
    fins = _burj_fins(e)
    joints = sorted({0.0, 1.0, *fins})
    over = 0.05 / (e.long or 1)
    _flank_patch(p, f, e, -over, 1 + over, z0, z1, _burj_glass(e, (z0 + z1) / 2))
    z = z0
    while z < z1 - 0.01:
        top = min(z1, z + BURJ_STOREY)
        colour = _burj_glass(e, (z + top) / 2)
        if round((z - BURJ_FOOT) / BURJ_STOREY) in plant:
            louvre = _mix(colour, (132, 120, 100), 0.4)
            _flank_patch(p, f, e, 0, 1, z, top, louvre)
            for k in range(1, 6):
                _flank_patch(p, f, e, 0, 1, z + k * 0.5 - 0.14, z + k * 0.5, shade(louvre, 0.7))
        else:
            for t0, t1 in pairwise(joints):
                a, b = e.at((t0 + t1) / 2)
                wave = 0.045 * math.sin(z / 8 + 2.3 * a + 1.7 * b)
                pick = rng.random()
                pane = shade(colour, 1 + wave + rng.uniform(-0.03, 0.03) if pick > 0.04 else 0.86)
                _flank_patch(p, f, e, t0, t1, z, top, pane)
            _flank_patch(p, f, e, 0, 1, z, z + 0.4, shade(colour, 0.82))
            _flank_patch(p, f, e, 0, 1, z + 0.4, z + 0.5, shade(colour, 1.16))
        z = top
    fin = _fin_steel(e, (z0 + z1) / 2)
    for t in fins:
        a, b = e.at(t)
        if _evening_sun(e.turn) > 0.4 and 0.02 < t < 0.98:
            c, d = e.at(t - 0.09 / e.long)
            _bar(p, _burj_at(f, c, d, z0), _burj_at(f, c, d, z1), 0.1 * METRE, shade(fin, 0.62))
        _bar(p, _burj_at(f, a, b, z0), _burj_at(f, a, b, z1), 0.18 * METRE, fin)


def _burj_block(
    p: Painter,
    f: Frame,
    flanks: list[Flank],
    z0: float,
    z1: float,
    plant: set[int],
    rng: random.Random,
) -> None:
    """A block of the Burj Khalifa on the Y `flanks` from `z0` up to `z1`: its seen walls and
    its flat roof."""
    for e in _seen_flanks(flanks):
        _burj_wall(p, f, e, z0, z1, plant, rng)
    p.polygon([_burj_at(f, *e.start, z1) for e in flanks], (206, 206, 202))


def _burj_crest(p: Painter, f: Frame, flanks: list[Flank], wing: int, z: float) -> None:
    """The crest left where wing `wing` of the block `flanks` steps back at `z`: the glass and
    fins of its round end running on up past the roof, tallest at its tip like a ship's prow."""
    nose = [e for e in flanks if e.wing == wing and e.part == "nose"]
    rise = [0.4 + 2.2 * math.sin(math.pi * j / len(nose)) ** 2 for j in range(len(nose) + 1)]
    for j, e in enumerate(nose):
        if e.facing <= 0.02:
            continue
        (a0, b0), (a1, b1) = e.start, e.end
        p.polygon(
            [
                _burj_at(f, a0, b0, z),
                _burj_at(f, a1, b1, z),
                _burj_at(f, a1, b1, z + rise[j + 1]),
                _burj_at(f, a0, b0, z + rise[j]),
            ],
            shade(_burj_glass(e, z), 1.05),
        )
        fin = _fin_steel(e, z)
        for (a, b), up in (((a0, b0), rise[j]), ((a1, b1), rise[j + 1])):
            _bar(p, _burj_at(f, a, b, z), _burj_at(f, a, b, z + up + 0.25), 0.18 * METRE, fin)
        _bar(
            p,
            _burj_at(f, a0, b0, z + rise[j]),
            _burj_at(f, a1, b1, z + rise[j + 1]),
            0.12 * METRE,
            fin,
        )


def _spire_stage(
    p: Painter,
    f: Frame,
    z0: float,
    z1: float,
    r0: float,
    r1: float,
    colour: RGB,
    sun: float = 0,
    ribs: bool = False,
) -> None:
    """A round stage of the spire from `z0` up to `z1`, tapering from `r0` round to `r1`, lit
    from the left and `sun` gilt by the evening sun, under a lid, with three steel ribs up it if
    `ribs`."""
    n = 12
    dark = _mix(shade(colour, 0.56), (96, 116, 150), 0.3)
    for j in range(n):
        t0, t1 = math.pi * j / n, math.pi * (j + 1) / n
        light = _evening_sun(math.degrees((t0 + t1) / 2))
        tone = _mix(dark, _mix(colour, EVENING_SUN, sun), light)
        if 0.65 < light < 0.85:
            tone = shade(tone, 1.12)
        p.polygon(
            [
                _burj_at(f, r0 * math.cos(t0), r0 * math.sin(t0), z0),
                _burj_at(f, r0 * math.cos(t1), r0 * math.sin(t1), z0),
                _burj_at(f, r1 * math.cos(t1), r1 * math.sin(t1), z1),
                _burj_at(f, r1 * math.cos(t0), r1 * math.sin(t0), z1),
            ],
            tone,
        )
    for t in (math.pi / 6, math.pi / 2, 5 * math.pi / 6) if ribs else ():
        light = _evening_sun(math.degrees(t))
        rib = _mix(shade(colour, 0.8), _mix((255, 252, 244), EVENING_SUN, sun), light)
        _bar(
            p,
            _burj_at(f, r0 * math.cos(t), r0 * math.sin(t), z0),
            _burj_at(f, r1 * math.cos(t), r1 * math.sin(t), z1),
            0.1 * METRE,
            rib,
        )
    p.polygon(
        [
            _burj_at(f, r1 * math.cos(t), r1 * math.sin(t), z1)
            for t in (math.pi * k / 10 for k in range(20))
        ],
        shade(colour, 1.06),
    )


def _burj_spire(p: Painter, f: Frame, z: float) -> float:
    """The spire on the Burj Khalifa's top from `z`: stages of steel tube each a little thinner
    and ringed at its top, the lower ones ribbed, into a needle whose tip the evening sun
    lights gold. Returns how high its tip stands."""
    steel = (204, 212, 222)
    for r0, r1, tall, ring in (
        (0.95, 0.84, 6.0, 0.15),
        (0.72, 0.63, 6.0, 0.12),
        (0.54, 0.46, 6.0, 0.1),
        (0.38, 0.31, 6.0, 0.08),
        (0.25, 0.18, 6.0, 0.06),
        (0.14, 0.03, 8.0, 0.0),
    ):
        sun = min(1.0, max(0.0, (z - 120) / 22))
        _spire_stage(p, f, z, z + tall, r0, r1, steel, sun, r0 > 0.5)
        z += tall
        if ring:
            _spire_stage(p, f, z - 0.3, z + 0.2, r1 + ring, r1 + ring, (222, 228, 234), sun)
    x, y = _burj_at(f, 0, 0, z)
    m = METRE
    p.blob(x - 0.12 * m, y - 0.12 * m, x + 0.12 * m, y + 0.3 * m, (255, 240, 190))
    return z


def _burj_podium(p: Painter, f: Frame, rng: random.Random) -> None:
    """The low podium round the Burj Khalifa's foot following its Y: walls of sandstone round a
    band of dark glass onto halls lit here and there, a planted edge along its roof, and the
    main entrance in the round end of its front wing, a glazed hall with a pair of glass doors
    2.2 m high under a slim steel canopy."""
    flanks = _y_plan((7.1, 7.1, 7.1), 5.6)
    seen = _seen_flanks(flanks)
    for e in seen:
        tone = 0.76 + 0.24 * _evening_sun(e.turn)
        stone = shade(SANDSTONE, tone)
        _flank_patch(p, f, e, 0, 1, 0.3, BURJ_FOOT, stone)
        _flank_patch(p, f, e, 0, 1, 0.8, 3.1, shade((56, 72, 92), tone))
        for t0, t1 in pairwise(sorted({0.0, 1.0, *_burj_fins(e)})):
            if rng.random() < 0.35:
                _flank_patch(p, f, e, t0, t1, 0.9, 3.0, shade((236, 224, 196), tone * 0.9))
        for t in _burj_fins(e):
            a, b = e.at(t)
            _bar(p, _burj_at(f, a, b, 0.8), _burj_at(f, a, b, 3.1), 0.32 * METRE, stone)
        _flank_patch(p, f, e, 0, 1, 3.1, 3.2, shade(stone, 0.72))
        _flank_patch(p, f, e, 0, 1, 3.62, 3.7, shade(stone, 0.84))
        _flank_patch(p, f, e, 0, 1, BURJ_FOOT - 0.1, BURJ_FOOT, shade(stone, 1.1))
    p.polygon([_burj_at(f, *e.start, BURJ_FOOT) for e in flanks], (206, 198, 180))
    hedge = BURJ_FOOT + 0.5
    for e in seen:
        _flank_patch(
            p,
            f,
            e,
            0.02,
            0.98,
            BURJ_FOOT,
            hedge,
            shade((70, 110, 56), 0.8 + 0.25 * _evening_sun(e.turn)),
            -0.45,
        )
        (a0, b0), (a1, b1) = e.at(0.02, -0.45), e.at(0.98, -0.45)
        (c0, d0), (c1, d1) = e.at(0.02, -1.0), e.at(0.98, -1.0)
        p.polygon(
            [
                _burj_at(f, a0, b0, hedge),
                _burj_at(f, a1, b1, hedge),
                _burj_at(f, c1, d1, hedge),
                _burj_at(f, c0, d0, hedge),
            ],
            (92, 132, 64),
        )
    nose = [e for e in flanks if e.wing == 0 and e.part == "nose"]
    for e in nose[2:6]:
        tone = 0.8 + 0.2 * _evening_sun(e.turn)
        frame = shade(STAINLESS, tone * 0.8)
        _flank_patch(p, f, e, 0.0, 1.0, 0.3, 3.1, shade((248, 238, 212), tone))
        for t in (0.0, 0.5, 1.0):
            a, b = e.at(t)
            _bar(p, _burj_at(f, a, b, 0.3), _burj_at(f, a, b, 3.1), 0.1 * METRE, frame)
        _flank_patch(p, f, e, 0.0, 1.0, 2.5, 2.58, frame)
    for e, handle in ((nose[3], 0.86), (nose[4], 0.14)):
        tone = 0.8 + 0.2 * _evening_sun(e.turn)
        _flank_patch(p, f, e, 0.04, 0.96, 0.3, 2.5, shade((62, 70, 78), tone))
        _flank_patch(p, f, e, 0.1, 0.9, 0.3, 2.44, shade((120, 132, 140), tone))
        _flank_patch(p, f, e, 0.1, 0.9, 1.3, 2.44, shade((150, 164, 172), tone))
        a, b = e.at(handle)
        _bar(
            p, _burj_at(f, a, b, 0.9), _burj_at(f, a, b, 1.6), 0.06 * METRE, shade(STAINLESS, tone)
        )
    canopy = nose[2:6]
    rim = [e.at(0, 1.0) for e in canopy] + [canopy[-1].at(1, 1.0)]
    wall = [e.at(0) for e in canopy] + [canopy[-1].at(1)]
    p.polygon([_burj_at(f, a, b, 3.0) for a, b in wall + rim[::-1]], shade(STAINLESS, 1.04))
    for start, end in pairwise(rim):
        e = Flank(start, end, "nose", 0)
        if e.facing > 0.02:
            tone = 0.62 + 0.3 * _evening_sun(e.turn)
            _flank_patch(p, f, e, 0, 1, 2.82, 3.0, shade(STAINLESS, tone))


def _burj_pool(p: Painter, f: Frame, a: float, b: float, ra: float, rb: float) -> None:
    """An oval pool sunk in the plaza at (a, b), `ra` across and `rb` deep, in a rim of pale
    stone: turquoise water, bright where it mirrors the sky, round the jets of a fountain."""
    m = METRE

    def oval(k: float, lift: float = 0.3) -> list[Point]:
        return [
            _burj_at(f, a + ra * k * math.cos(t), b + rb * k * math.sin(t), lift)
            for t in (math.pi * j / 16 for j in range(32))
        ]

    p.polygon(oval(1.0), (238, 232, 216))
    p.polygon(oval(0.86), (46, 140, 160))
    p.polygon(oval(0.8, 0.22), (64, 178, 192))
    p.glaze(oval(0.6, 0.22)[16:] + oval(0.3, 0.22)[16:][::-1], (196, 240, 244), 0.5)
    x, y = _burj_at(f, a, b, 0.22)
    for dx, tall in ((-0.35, 2.2), (0.0, 3.2), (0.35, 2.4)):
        _bar(p, (x + dx * 0.4 * m, y), (x + dx * m, y - tall * m), 0.09 * m, (236, 248, 252))
    p.soft([(x - 0.7 * m, y - 3.4 * m, x + 0.7 * m, y + 0.3 * m)], (236, 248, 252), 0.4, 0.3 * m)


def _date_palm(
    p: Painter, f: Frame, a: float, b: float, tall: float, lean: float, rng: random.Random
) -> None:
    """A date palm rooted at (a, b) on the Burj Khalifa's plaza: a slim ringed trunk `tall`
    high, leaning `lean` metres to the right at its crown, under a crown of arching feathery
    fronds and bunches of dates."""
    m = METRE
    x, y = _burj_at(f, a, b, 0.3)
    bark = (150, 120, 84)

    def spine(t: float) -> Point:
        return x + lean * m * t * t, y - tall * m * t

    steps = 12
    core = [spine(k / steps) for k in range(steps + 1)]
    half = [(0.24 - 0.07 * k / steps) * m for k in range(steps + 1)]
    lit = [(cx - w, cy) for (cx, cy), w in zip(core, half, strict=True)]
    mid = [(cx + w * 0.25, cy) for (cx, cy), w in zip(core, half, strict=True)]
    dark = [(cx + w, cy) for (cx, cy), w in zip(core, half, strict=True)]
    p.polygon(lit + mid[::-1], bark)
    p.polygon(mid + dark[::-1], shade(bark, 0.66))
    rings = round(tall / 0.32)
    for k in range(1, rings):
        cx, cy = spine(k / rings)
        w = (0.24 - 0.07 * k / rings) * m
        _bar(p, (cx - w, cy + 0.06 * m), (cx + w, cy - 0.06 * m), 0.06 * m, shade(bark, 0.6))
    tx, ty = spine(1)
    fronds = []
    for k in range(13):
        turn = 2 * math.pi * k / 13 + rng.uniform(-0.15, 0.15)
        fronds.append((math.sin(turn), turn, rng.uniform(2.3, 2.9), rng.uniform(0.4, 0.8)))
    date = (196, 112, 44)
    for side in (-1, 1):
        bx, by = tx + side * 0.35 * m, ty + 0.35 * m
        p.blob(bx - 0.3 * m, by, bx + 0.3 * m, by + 0.7 * m, shade(date, 1 if side < 0 else 0.75))
    for depth, turn, long, lift in sorted(fronds):
        _palm_frond(p, (tx, ty), turn, long, lift, depth)
    p.blob(tx - 0.3 * m, ty - 0.25 * m, tx + 0.3 * m, ty + 0.2 * m, (98, 110, 52))


def _palm_frond(
    p: Painter, crown: Point, turn: float, long: float, lift: float, depth: float
) -> None:
    """One palm frond from `crown` reaching `long` metres out `turn` round from the right
    towards the viewer, rising `lift` before it arches down, its leaflets set in a V along both
    sides of its midrib, darker the further back it stands (`depth` from -1 at the back to 1 at
    the front) and lit gold-green where it turns to the evening sun."""
    m = METRE
    x, y = crown
    ca, sb = math.cos(turn), math.sin(turn)
    root = math.sqrt(0.5)

    def at(t: float, side: float = 0, drop: float = 0) -> Point:
        a = ca * long * t - sb * side
        b = sb * long * t + ca * side
        z = lift * 2.4 * t - (lift * 2.4 + 1.2) * t**2.2 - drop
        return x + a / root * m, y + (b * root - z) * m

    sun = min(1.0, max(0.0, 0.5 - 0.6 * ca))
    green = _mix((40, 66, 38), (66, 100, 48), 0.5 + 0.5 * depth)
    leaf = _mix(green, (150, 162, 76), sun * (0.35 + 0.35 * depth))
    steps = 12
    rib = [at(k / steps) for k in range(steps + 1)]
    for k in range(2, steps + 1):
        t = k / steps
        reach = 0.62 * (1 - 0.6 * t)
        for side in (-1, 1):
            tone = shade(leaf, 1.0 if side * sb >= 0 else 0.8)
            _bar(p, rib[k], at(t + 0.07, side * reach, 0.18 + 0.12 * t), 0.11 * m, tone)
    for a, b in pairwise(rib):
        _bar(p, a, b, 0.08 * m, shade(leaf, 1.2))


def _burj_khalifa(p: Painter, rng: random.Random) -> None:
    """The Burj Khalifa, the tallest tower in the world, its tip 150 m up: a Y of three wings
    round a hexagonal core, each ending in a rounded prow, in silver-blue mirror glass ruled by
    a fine line at every floor and by stainless steel fins catching the light, banded by
    louvred plant floors. Its wings step back one after another in a spiral as it rises, each
    step crested by the fins of its prow, so it tapers in many steps into a slender spire of
    steel stages ringed one above the other. The low evening sun turns its lit side from silver
    to warm gold the higher it climbs and lights the tip of its spire gold. It stands on a low
    sandstone podium following its Y, planted along its roof, its entrance a glazed hall with
    glass doors under a slim steel canopy, on a paved plaza with date palms and a pool round a
    fountain."""
    f = _centred(15.0, 15.0)
    plaza = (218, 208, 186)
    _hall(p, f, (0, 15, 0, 15), 0, 0.3, shade(plaza, 0.95), plaza)
    for k in range(1, 10):
        s = 1.5 * k
        _bar(p, f.at(s, 0.1, 0.3), f.at(s, 14.9, 0.3), 0.05 * METRE, shade(plaza, 0.9))
        _bar(p, f.at(0.1, s, 0.3), f.at(14.9, s, 0.3), 0.05 * METRE, shade(plaza, 0.9))
    _burj_pool(p, f, 3.8, 4.9, 1.6, 0.9)
    _burj_podium(p, f, rng)
    wide = 3.6
    reach = [6.0, 6.0, 6.0]
    plant = {10, 20, 29}
    z = BURJ_FOOT
    below: list[Flank] = []
    for k, storeys in enumerate((3, 3, 3, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 1, 1, 1)):
        flanks = _y_plan((reach[0], reach[1], reach[2]), wide)
        _burj_block(p, f, flanks, z, z + storeys * BURJ_STOREY, plant, rng)
        if below and k <= 15:
            _burj_crest(p, f, below, (k - 1) % 3, z)
        below = flanks
        z += storeys * BURJ_STOREY
        if k < 15:
            reach[k % 3] -= 0.75
            wide -= 0.25 if k >= 9 else 0.0
        else:
            wide *= 0.78
            reach = [r * 0.78 for r in reach]
    _burj_spire(p, f, z)
    for a, b, tall, lean in (
        (-6.2, 1.8, 6.8, -0.5),
        (6.2, 3.0, 7.4, 0.5),
        (-4.3, 5.6, 6.0, -0.3),
        (2.6, 7.6, 5.4, 0.4),
    ):
        _date_palm(p, f, a, b, tall, lean, rng)


ALUMINIUM: RGB = (132, 140, 164)

DUSK_GLASS: RGB = (34, 40, 60)

DUSK_STEEL: RGB = (60, 68, 94)

DUSK_COLUMN: RGB = (88, 98, 128)

OFFICE_LIGHTS: tuple[RGB, ...] = ((255, 226, 140), (255, 208, 106), (248, 190, 88), (255, 240, 182))

WARNING_RED: RGB = (236, 46, 36)

GRANITE: RGB = (184, 178, 170)

LOBBY_GOLD: RGB = (250, 214, 132)


def _fade(
    p: Painter,
    face: Face,
    s0: float,
    s1: float,
    z0: float,
    z1: float,
    colour: RGB,
    a0: float,
    a1: float,
    steps: int = 14,
) -> None:
    """A see-through wash of `colour` over a wall from `s0` to `s1` along it, growing from `a0`
    opaque at `z0` to `a1` at `z1`, such as the sky's sheen on metal and glass."""
    for k in range(steps):
        za, zb = z0 + (z1 - z0) * k / steps, z0 + (z1 - z0) * (k + 1) / steps
        alpha = a0 + (a1 - a0) * (k + 0.5) / steps
        if alpha > 0.005:
            p.glaze(
                [face.at(s0, za), face.at(s1, za), face.at(s1, zb), face.at(s0, zb)], colour, alpha
            )


def _plaza(p: Painter, f: Frame, ground: tuple[float, float, float, float], rise: float) -> None:
    """A raised plaza of pale granite slabs laid in a grid, a step down at its edge."""
    u0, u1, v0, v1 = ground
    _hall(p, f, ground, 0, rise, shade(GRANITE, 0.86), GRANITE)
    joint = shade(GRANITE, 0.88)
    u = u0 + 1.5
    while u < u1 - 0.1:
        _bar(p, f.at(u, v0, rise), f.at(u, v1, rise), 0.04 * METRE, joint)
        u += 1.5
    v = v0 + 1.5
    while v < v1 - 0.1:
        _bar(p, f.at(u0, v, rise), f.at(u1, v, rise), 0.04 * METRE, joint)
        v += 1.5


def _fountain(p: Painter, f: Frame, u: float, v: float, z: float, r: float) -> None:
    """A round fountain in a granite basin, its water rippling round a jet in the middle."""
    m = METRE
    x, y = f.at(u, v, z)
    p.ellipse(
        x - r * 1.41 * m,
        y - r * 0.71 * m - 0.4 * m,
        x + r * 1.41 * m,
        y + r * 0.71 * m,
        shade(GRANITE, 0.92),
    )
    p.blob(
        x - r * 1.41 * m,
        y - r * 0.71 * m - 0.4 * m,
        x + r * 1.41 * m,
        y + r * 0.71 * m - 0.4 * m,
        shade(GRANITE, 1.08),
    )
    w = r - 0.25
    p.blob(
        x - w * 1.41 * m,
        y - w * 0.71 * m - 0.4 * m,
        x + w * 1.41 * m,
        y + w * 0.71 * m - 0.4 * m,
        (70, 120, 150),
    )
    for k, tone in ((0.7, (96, 150, 178)), (0.4, (130, 180, 204))):
        q = w * k
        p.blob(
            x - q * 1.41 * m,
            y - q * 0.71 * m - 0.4 * m,
            x + q * 1.41 * m,
            y + q * 0.71 * m - 0.4 * m,
            tone,
        )
    p.soft(
        [(x - 0.25 * m, y - 2.6 * m, x + 0.25 * m, y - 0.4 * m)], (236, 246, 250), 0.85, 0.12 * m
    )


def _lancet_head(s0: float, s1: float, spring: float, apex: float) -> list[tuple[float, float]]:
    """The outline (s, z) of a tall pointed arch from its left jamb at `s0` round over its point at
    `apex` to its right jamb at `s1`, both springing at `spring`."""
    h = (s1 - s0) / 2
    rise = apex - spring
    r = (h * h + rise * rise) / (2 * h)
    top = math.asin(min(1.0, rise / r))
    left = [
        (s0 + r * (1 - math.cos(top * k / 8)), spring + r * math.sin(top * k / 8)) for k in range(9)
    ]
    right = [
        (s1 - r * (1 - math.cos(top * k / 8)), spring + r * math.sin(top * k / 8))
        for k in range(8, -1, -1)
    ]
    return left + right[1:]


def _lancet(face: Face, s0: float, s1: float, z0: float, spring: float, apex: float) -> list[Point]:
    """The outline of a tall pointed arch on a wall, from the foot of its left jamb at `s0` up and
    over its point and down to the foot of its right jamb at `s1`."""
    head = _lancet_head(s0, s1, spring, apex)
    return [face.at(s0, z0), *[face.at(s, z) for s, z in head], face.at(s1, z0)]


def _trade_lobby(
    p: Painter, face: Face, columns: list[float], z0: float, high: float, doors: tuple[int, ...]
) -> None:
    """The foot of a tower of the World Trade Center: its slim columns merging three into one,
    each trunk branching up into its three like a tree, so that between the trunks open tall
    pointed arches glazed round a lobby lit gold, with doors at true size in some of them."""
    width = columns[0] + columns[-1]
    pitch = columns[1] - columns[0]
    _pane(p, face, 0, width, z0, z0 + high, ALUMINIUM)
    trunks = columns[::3]
    half = 0.17
    spring, apex = z0 + high * 0.5, z0 + high - 0.15
    deep = 0.12
    mullion = shade(TOWER_GOLD, 0.62)
    for k, (a, b) in enumerate(pairwise(trunks)):
        s0, s1 = a + half, b - half
        p.polygon(_lancet(face, s0, s1, z0, spring, apex), face.tone(ALUMINIUM, 0.66))
        g0, g1 = (s0 + deep, s1) if face.lit else (s0, s1 - deep)
        p.polygon(_lancet(face, g0, g1, z0, spring - 0.1, apex - 0.25), face.tone(LOBBY_GOLD))
        p.polygon(
            _lancet(face, g0 + 0.07, g1 - 0.07, z0, spring - 0.1, apex - 0.6),
            face.tone((242, 190, 98)),
        )
        mid = (g0 + g1) / 2
        _rod(p, face, (mid, z0), (mid, apex - 0.7), 0.05, mullion)
        for z in (z0 + 2.4, z0 + 4.6, spring - 0.1):
            _rod(p, face, (g0, z), (g1, z), 0.05, mullion)
        _shadow(p, face, g0, g1, spring, apex, 0.16)
        if k in doors:
            _pane(p, face, g0 + 0.06, g1 - 0.06, z0, z0 + 2.25, (92, 72, 46))
            _pane(p, face, g0 + 0.12, g1 - 0.12, z0, z0 + 2.17, (190, 140, 66))
            _rod(p, face, (mid, z0), (mid, z0 + 2.17), 0.05, (70, 56, 40))
    for a in trunks:
        for side in (-1, 1):
            gap = a + side * pitch / 2
            if 0 < gap < width:
                p.polygon(
                    [
                        face.at(gap - 0.07, z0 + high),
                        face.at(gap + 0.07, z0 + high),
                        face.at(a + side * 0.07, z0 + high - 1.9),
                    ],
                    face.tone(DUSK_GLASS),
                )
        _pane(p, face, max(0.0, a - half), a - half + 0.07, z0, z0 + high, ALUMINIUM, k=1.1)
        _pane(p, face, a + half - 0.06, min(width, a + half), z0, spring, ALUMINIUM, k=0.82)


def _lit_floors(
    p: Painter,
    face: Face,
    columns: list[float],
    z0: float,
    z1: float,
    dark: tuple[tuple[float, float], ...],
    rng: random.Random,
) -> None:
    """The offices of a tower at dusk from `z0` up to `z1`, a storey to every two columns: each
    floor's slit windows lit warm in long runs, the light spilling onto the columns between them,
    most floors busy, some half empty and a few dark, none in the plant floors `dark` (z0, z1)."""
    pitch = columns[1] - columns[0]
    width = columns[0] + columns[-1]
    storey = 2 * pitch
    lamp = 1.0 if face.lit else 1.08
    edges = [0.0, *columns]
    ends = [*columns, width]
    z = z0
    while z + storey <= z1 + 0.01:
        if not any(lo - storey < z < hi for lo, hi in dark):
            pick = rng.random()
            busy = 0.93 if pick < 0.66 else 0.55 if pick < 0.9 else 0.15
            tint = rng.choice(OFFICE_LIGHTS)
            j = 0
            while j < len(edges):
                run = rng.randint(3, 12)
                last = min(j + run, len(edges)) - 1
                if rng.random() < busy:
                    colour = tint if rng.random() < 0.7 else rng.choice(OFFICE_LIGHTS)
                    s0, s1 = edges[j], ends[last]
                    _pane(p, face, s0, s1, z, z + storey / 3, colour, k=0.34)
                    _pane(p, face, s0, s1, z + storey / 3, z + storey, colour, k=lamp)
                    for s in columns[j:last]:
                        _pane(
                            p, face, s - 0.05, s + 0.05, z + storey / 3, z + storey, colour, k=0.34
                        )
                j += run
        z += storey


def _air_lights(p: Painter, f: Frame, ground: tuple[float, float, float, float], z: float) -> None:
    """Red aircraft warning lights round the parapet of a roof, each glowing faintly."""
    m = METRE
    u0, u1, v0, v1 = ground
    spots: list[tuple[float, float]] = []
    for k in range(6):
        t = k / 5
        spots += [(u0 + (u1 - u0) * t, v1), (u0, v0 + (v1 - v0) * t)]
        spots += [(u0 + (u1 - u0) * t, v0), (u1, v0 + (v1 - v0) * t)]
    for u, v in sorted(set(spots), key=lambda s: s[0] - s[1]):
        x, y = f.at(u, v, z)
        p.soft([(x - 0.5 * m, y - 0.5 * m, x + 0.5 * m, y + 0.3 * m)], WARNING_RED, 0.35, 0.25 * m)
        p.blob(x - 0.14 * m, y - 0.22 * m, x + 0.14 * m, y, WARNING_RED)


def _trade_tower(
    p: Painter,
    f: Frame,
    ground: tuple[float, float, float, float],
    z0: float,
    top: float,
    mast: bool,
    rng: random.Random,
) -> None:
    """One tower of the World Trade Center at dusk: a plain square shaft of dark blue-grey
    aluminium ruled from its foot to its roof by a dense pinstripe of slim columns, the slit
    windows between them lit warm in long runs over most of its floors, two dark rows of plant
    floors at a third and two thirds of its height and a dark crown ringed by red aircraft
    lights, its columns merging at its foot into pointed arches round a lobby lit gold."""
    u0, u1, v0, v1 = ground
    width = u1 - u0
    pitch = width / 16
    columns = [pitch / 2 + pitch * k for k in range(16)]
    lobby = 11.5
    plant = tuple((top * share, top * share + 2.2) for share in (0.36, 0.68))
    lit, side = _hall(p, f, ground, z0, top, DUSK_GLASS, (70, 76, 92))
    storey = 2 * pitch
    for face in (lit, side):
        z = z0 + lobby
        while z < top:
            _pane(p, face, 0, width, z, min(top, z + storey / 3), DUSK_STEEL)
            z += storey
        for s in columns:
            _pane(p, face, s - 0.05, s + 0.05, z0 + lobby, top, DUSK_COLUMN)
        _lit_floors(p, face, columns, z0 + lobby, top - 1.6, plant, rng)
        for zb, zt in (*plant, (top - 1.6, top)):
            _pane(p, face, 0, width, zb, zt, shade(DUSK_STEEL, 1.08))
            z = zb + 0.3
            while z < zt - 0.2:
                _rod(p, face, (0, z), (width, z), 0.1, shade(DUSK_STEEL, 0.7))
                z += 0.45
            for s in columns:
                _pane(p, face, s - 0.05, s + 0.05, zb, zt, DUSK_COLUMN)
        _fade(p, face, 0, width, z0 + lobby, top, (110, 130, 190), 0.0, 0.08 if face.lit else 0.03)
        _trade_lobby(p, face, columns, z0, lobby, (1, 3) if face.lit else ())
        _ledge(p, face, -0.05, width + 0.05, top + 0.2, 0.08, 0.5, DUSK_COLUMN)
    cu, cv = (u0 + u1) / 2, (v0 + v1) / 2
    _hall(
        p,
        f,
        (cu - 1.6, cu + 0.4, cv - 0.6, cv + 1.6),
        top + 0.2,
        top + 1.6,
        (62, 68, 86),
        (84, 90, 108),
    )
    _hall(
        p,
        f,
        (u0 + 0.6, u0 + 1.6, v1 - 2.0, v1 - 0.6),
        top + 0.2,
        top + 1.0,
        (58, 64, 80),
        (80, 86, 102),
    )
    _air_lights(p, f, ground, top + 0.3)
    if mast:
        _antenna_mast(p, f, cu, cv, top + 0.2)


def _antenna_mast(p: Painter, f: Frame, u: float, v: float, z: float) -> None:
    """The broadcast mast of the north tower: a white housing on the roof, a tapering white mast
    ringed by gantries and hung with the dishes and panels of the stations it carries, banded
    red and white up its upper half to a slim whip under a red warning light."""
    m = METRE
    x, y = f.at(u, v, z)
    white, dark = (228, 230, 232), (176, 180, 186)
    _hall(p, f, (u - 0.9, u + 0.9, v - 0.9, v + 0.9), z, z + 3.0, white, (200, 202, 206))
    sections = ((3.0, 13.0, 0.75, 0.55), (13.0, 22.0, 0.45, 0.3), (22.0, 30.0, 0.16, 0.06))
    for lo, hi, w0, w1 in sections:
        p.polygon(
            [
                (x - w0 * m, y - lo * m),
                (x + w0 * m, y - lo * m),
                (x + w1 * m, y - hi * m),
                (x - w1 * m, y - hi * m),
            ],
            white,
        )
        p.polygon(
            [
                (x + 0.1 * w0 * m, y - lo * m),
                (x + w0 * m, y - lo * m),
                (x + w1 * m, y - hi * m),
                (x + 0.1 * w1 * m, y - hi * m),
            ],
            dark,
        )
        if hi < 29:
            h = hi - lo
            for k in range(1, int(h / 1.2)):
                zz = lo + k * 1.2
                w = w0 + (w1 - w0) * k * 1.2 / h
                _bar(
                    p,
                    (x - w * m, y - zz * m),
                    (x + w * m, y - (zz + 1.2) * m),
                    0.04 * m,
                    (150, 154, 160),
                )
                _bar(
                    p,
                    (x + w * m, y - zz * m),
                    (x - w * m, y - (zz + 1.2) * m),
                    0.04 * m,
                    (150, 154, 160),
                )
    zz = 15.0
    while zz < 29.6:
        w = 0.45 + (0.3 - 0.45) * (zz - 13.0) / 9.0 if zz < 22 else 0.16 - 0.1 * (zz - 22.0) / 8.0
        hi = min(30.0, zz + 1.1)
        p.polygon(
            [
                (x - w * m, y - zz * m),
                (x + w * m, y - zz * m),
                (x + w * m, y - hi * m),
                (x - w * m, y - hi * m),
            ],
            WARNING_RED,
        )
        p.polygon(
            [
                (x + 0.1 * w * m, y - zz * m),
                (x + w * m, y - zz * m),
                (x + w * m, y - hi * m),
                (x + 0.1 * w * m, y - hi * m),
            ],
            shade(WARNING_RED, 0.72),
        )
        zz += 2.2
    for zz, w in ((13.0, 1.1), (22.0, 0.7), (8.0, 0.95)):
        p.ellipse(
            x - w * m, y - zz * m - 0.25 * m, x + w * m, y - zz * m + 0.25 * m, (170, 174, 180)
        )
    for zz, side in ((10.5, -1), (17.5, 1), (19.0, -1)):
        cx = x + side * 0.7 * m
        p.ellipse(
            cx - 0.32 * m,
            y - zz * m - 0.4 * m,
            cx + 0.32 * m,
            y - zz * m + 0.4 * m,
            (214, 216, 220),
        )
    p.soft([(x - 0.6 * m, y - 30.8 * m, x + 0.6 * m, y - 29.6 * m)], WARNING_RED, 0.5, 0.3 * m)
    p.blob(x - 0.18 * m, y - 30.45 * m, x + 0.18 * m, y - 29.9 * m, (255, 70, 56))


def _twin_towers(p: Painter, rng: random.Random) -> None:
    """The twin towers of the World Trade Center at dusk on their granite plaza, set diagonally
    apart: two plain square shafts of dark blue-grey aluminium glowing like tall lanterns, the
    slit windows between their dense pinstripe of slim columns lit warm in long runs over most
    floors and a mosaic of darker ones, crossed by two dark rows of plant floors at a third and
    two thirds of their height, red aircraft lights round their parapets, their columns merging
    at the foot into tall pointed arches round lobbies lit gold; the north tower at the back
    carries a tall white broadcast mast banded red under a red light, and a fountain plays on
    the plaza before the south tower."""
    f = _centred(15.0, 11.5)
    rise = 0.3
    _plaza(p, f, (0, 15.0, 0, 11.5), rise)
    _fountain(p, f, 11.6, 2.2, rise, 1.4)
    # Sixteen columns to a face 6.46 m wide come every three pixels at the master size, so the
    # pinstripe shrinks without moiré; the towers stand thirty columns apart to keep in step.
    square = 6.46
    _trade_tower(p, f, (0.25, 0.25 + square, 0.5, 0.5 + square), rise, 95.0, True, rng)
    _trade_tower(p, f, (8.36, 8.36 + square, 4.5, 4.5 + square), rise, 95.0, False, rng)


BLACK_STEEL: RGB = (34, 33, 36)

BRONZE_GLASS: RGB = (70, 60, 52)

TUBE = 4.4

TUBE_TOPS: dict[tuple[int, int], float] = {
    (0, 0): 66.0,
    (1, 0): 88.0,
    (2, 0): 50.0,
    (0, 1): 100.0,
    (1, 1): 100.0,
    (2, 1): 88.0,
    (0, 2): 50.0,
    (1, 2): 88.0,
    (2, 2): 66.0,
}

BELTS = (27.0, 60.0, 82.0)


def _tube_face(p: Painter, face: Face, top: float, lobby: float, rng: random.Random) -> None:
    """A face of one tube of the Sears Tower: black anodised aluminium framing bronze-tinted glass,
    a storey to every 3.3 m with a black spandrel and slim black mullions, some rooms lit warm, a
    dark belt of louvres at the plant floors and at its top, and a glazed lobby at its foot."""
    width = TUBE
    bays = 8
    bay = width / bays
    z = lobby
    while z < top - 2.6:
        _pane(p, face, 0, width, z, z + 0.9, BLACK_STEEL)
        for k in range(bays):
            if rng.random() < 0.18:
                _pane(
                    p,
                    face,
                    k * bay,
                    (k + 1) * bay,
                    z + 0.95,
                    z + 3.25,
                    rng.choice(WARM_LIGHTS),
                    k=0.9,
                )
        z += 3.3
    for k in range(bays + 1):
        wide = 0.16 if k in (0, bays // 2, bays) else 0.07
        _rod(p, face, (k * bay, lobby), (k * bay, top), wide, (24, 24, 26))
    for zb in [b for b in BELTS if b + 3.0 < top] + [top - 2.6]:
        _pane(p, face, 0, width, zb, zb + 2.6, (40, 39, 42))
        for zz in (zb + 0.6, zb + 1.2, zb + 1.8):
            _rod(p, face, (0, zz), (width, zz), 0.09, (58, 56, 58))
    _pane(p, face, 0, width, 0.25, lobby - 0.9, (206, 152, 92))
    _fade(p, face, 0, width, 0.25, lobby - 0.9, (40, 30, 24), 0.0, 0.55, 6)
    for k in range(9):
        _rod(p, face, (width * k / 8, 0.25), (width * k / 8, lobby - 0.9), 0.05, (40, 36, 34))
    _rod(p, face, (0, 2.7), (width, 2.7), 0.1, (40, 36, 34))
    _pane(p, face, 0, width, lobby - 0.9, lobby, BLACK_STEEL)
    for k in range(3):
        s = width * k / 2
        for out in (0.0, 0.12, 0.25):
            _pane(p, face, s - 0.16, s + 0.16, 0.25, lobby - 0.9, BLACK_STEEL, out)
    _fade(p, face, 0, width, lobby, top, (170, 190, 214), 0.04, 0.2 if face.lit else 0.07)


def _vault(p: Painter, face: Face, s: float, z: float, r: float, out: float) -> None:
    """A glass barrel vault standing out from a wall on glazed sides over a door, lit warm inside,
    its steel ribs arching over it and its glass catching the sky."""
    m = METRE
    steel = (44, 44, 48)
    ring = [
        (s + r * math.cos(math.pi * k / 12), z + r * math.sin(math.pi * k / 12)) for k in range(13)
    ]
    p.polygon(
        [
            face.at(s + r, 0.25),
            face.at(s + r, 0.25, out),
            face.at(s + r, z, out),
            face.at(s + r, z),
        ],
        shade((214, 166, 104), SHADED),
    )
    for k in range(4):
        o = out * k / 3
        _bar(p, face.at(s + r, 0.25, o), face.at(s + r, z, o), 0.06 * m, shade(steel, SHADED))
    for k, ((sa, za), (sb, zb)) in reversed(list(enumerate(pairwise(ring)))):
        lift = math.sin(math.pi * (k + 0.5) / 12)
        tone = 0.8 + 0.3 * lift if k < 6 else 1.1
        p.polygon(
            [face.at(sa, za), face.at(sb, zb), face.at(sb, zb, out), face.at(sa, za, out)],
            shade((146, 162, 174), tone),
        )
    for k in range(5):
        o = out * k / 5
        for (sa, za), (sb, zb) in list(pairwise(ring))[:9]:
            _bar(p, face.at(sa, za, o), face.at(sb, zb, o), 0.05 * m, steel)
    _bar(p, face.at(s, z + r), face.at(s, z + r, out), 0.05 * m, steel)
    p.polygon(
        [
            face.at(s + r, 0.25, out),
            *[face.at(sa, za, out) for sa, za in ring],
            face.at(s - r, 0.25, out),
        ],
        face.tone((236, 190, 124)),
    )
    for k in range(-2, 3):
        sk = s + r * k / 3
        zk = z + math.sqrt(max(0.0, r * r - (sk - s) ** 2))
        _bar(p, face.at(sk, 2.4, out), face.at(sk, zk, out), 0.05 * m, steel)
    _bar(p, face.at(s - r, 2.4, out), face.at(s + r, 2.4, out), 0.06 * m, steel)
    _pane(p, face, s - r, s - 0.95, 0.25, 2.4, (190, 140, 84), out)
    _pane(p, face, s + 0.95, s + r, 0.25, 2.4, (190, 140, 84), out)
    _pane(p, face, s - 0.95, s + 0.95, 0.25, 2.45, steel, out)
    _pane(p, face, s - 0.85, s - 0.05, 0.25, 2.35, (150, 104, 58), out)
    _pane(p, face, s + 0.05, s + 0.85, 0.25, 2.35, (150, 104, 58), out)
    for k in (-0.45, 0.45):
        _bar(p, face.at(s + k, 1.0, out), face.at(s + k, 1.5, out), 0.05 * m, (210, 214, 220))
    for (sa, za), (sb, zb) in pairwise(ring):
        _bar(p, face.at(sa, za, out), face.at(sb, zb, out), 0.12 * m, steel)
    for o in (out, 0):
        _bar(p, face.at(s + r, 0.25, o), face.at(s + r, z, o), 0.1 * m, steel)


def _sears_antennas(
    p: Painter, f: Frame, spots: tuple[tuple[float, float, float], ...], z: float
) -> None:
    """The two white antennas on the roof, each a stout lower mast and a slim upper one with
    gantries between, the top of each lit in gold against the sky."""
    m = METRE
    white, dark = (236, 236, 232), (186, 188, 186)
    for u, v, tall in spots:
        x, y = f.at(u, v, z)
        tip = y - tall * m
        p.soft(
            [(x - 1.2 * m, tip - 1.4 * m, x + 1.2 * m, tip + 6.5 * m)],
            (255, 214, 120),
            0.45,
            1.0 * m,
        )
        for lo, hi, w0, w1 in (
            (0, tall * 0.4, 0.55, 0.42),
            (tall * 0.4, tall * 0.75, 0.3, 0.2),
            (tall * 0.75, tall, 0.13, 0.05),
        ):
            p.polygon(
                [
                    (x - w0 * m, y - lo * m),
                    (x + w0 * m, y - lo * m),
                    (x + w1 * m, y - hi * m),
                    (x - w1 * m, y - hi * m),
                ],
                white,
            )
            p.polygon(
                [
                    (x, y - lo * m),
                    (x + w0 * m, y - lo * m),
                    (x + w1 * m, y - hi * m),
                    (x, y - hi * m),
                ],
                dark,
            )
        for h, w in ((tall * 0.4, 0.75), (tall * 0.75, 0.45), (tall * 0.2, 0.65)):
            p.ellipse(
                x - w * m, y - h * m - 0.2 * m, x + w * m, y - h * m + 0.2 * m, (200, 200, 198)
            )
        glow = tall * 0.8
        p.polygon(
            [
                (x - 0.12 * m, y - glow * m),
                (x + 0.12 * m, y - glow * m),
                (x + 0.05 * m, tip),
                (x - 0.05 * m, tip),
            ],
            TOWER_GOLD,
        )
        p.polygon(
            [
                (x - 0.05 * m, y - glow * m),
                (x + 0.05 * m, y - glow * m),
                (x + 0.02 * m, tip),
                (x - 0.02 * m, tip),
            ],
            (255, 240, 180),
        )
        p.blob(x - 0.2 * m, tip - 0.3 * m, x + 0.2 * m, tip + 0.1 * m, (255, 236, 160))


def _sears_tower(p: Painter, rng: random.Random) -> None:
    """The Sears Tower: a bundle of nine square tubes of black anodised aluminium and bronze-tinted
    glass, ending at four heights so that it steps back to the sky in its famous stagger, two
    tubes at half its height, two at two thirds, three near its top and two to its roof; dark
    belts of louvres girdle it at the plant floors, rooms lit warm are scattered over it, a glass
    barrel vault lit warm shelters its door, and two white antennas on its roof are lit gold at
    their tips."""
    f = _centred(3 * TUBE, 3 * TUBE)
    whole = 3 * TUBE
    lobby = 5.0
    _hall(p, f, (-0.5, whole + 0.5, -2.0, whole + 0.5), 0, 0.25, (112, 110, 108), (146, 142, 138))
    for i, j in sorted(TUBE_TOPS, key=lambda c: c[0] - c[1]):
        top = TUBE_TOPS[(i, j)]
        ground = (i * TUBE, (i + 1) * TUBE, j * TUBE, (j + 1) * TUBE)
        lit, side = _hall(p, f, ground, 0.25, top, BRONZE_GLASS, (86, 86, 90))
        for face in (lit, side):
            _tube_face(p, face, top, lobby, rng)
            _ledge(p, face, -0.02, TUBE + 0.02, top + 0.15, 0.06, 0.3, (96, 96, 102))
        if top < 100:
            u0, _, v0, _ = ground
            _hall(
                p,
                f,
                (u0 + 1.2, u0 + 2.6, v0 + 1.4, v0 + 2.8),
                top + 0.15,
                top + 1.2,
                (52, 52, 56),
                (76, 76, 80),
            )
    _hall(p, f, (2.0, 6.8, 5.6, 7.8), 100.15, 102.4, (44, 44, 48), (70, 70, 74))
    _vault(p, Face(f, 0, 0, True), TUBE * 1.5, 3.0, 1.8, 1.9)
    _sears_antennas(p, f, ((1.6, 6.8, 25.0), (7.2, 6.4, 22.0)), 100.15)


def _centred(length: float, depth: float) -> Frame:
    """The frame of a block `length` along its lit wall and `depth` back, centred on the
    sprite's anchor."""
    return Frame(-(length + depth) / 2 * METRE, -(length - depth) / 4 * METRE)


TOWERS = (
    _terraced_tower,
    _deco_tower,
    _glass_slab,
    _blue_tower,
    _postmodern_tower,
    _one_wtc,
    _zlota_44,
    _twin_towers,
    _sears_tower,
    _burj_khalifa,
)


def skyscraper(look: int = 0) -> Sprite:
    """A skyscraper, the legendary tier of homes, every one picked out in gold: `look` picks
    one of TOWERS, a terraced modern tower of flats, an Art Deco tower floodlit in gold, a
    glass slab of the 1960s, a slim blue glass tower of the 1970s, a postmodern tower of the
    1980s, or one of the famous towers: One World Trade Center, Złota 44, the twin towers of
    the World Trade Center, the Sears Tower and the Burj Khalifa."""
    p = Painter(34, 125, (15, 117))
    p.shadow(8, 2.8, 9)
    TOWERS[look](p, random.Random(look * 389 + 11))
    return p.sprite()


BUFF: RGB = (222, 198, 148)

RIDGE_TILE: RGB = (152, 78, 56)

CAST_IRON: RGB = (38, 58, 50)


@dataclass(frozen=True)
class Slant(Face):
    """A wall standing across a block's corner at 45 degrees, so it faces the viewer full on:
    `s` along it from its left end at (u, v), running back to the right, `z` up and `o` out of
    it, as bright as halfway between a lit wall and a shaded one."""

    def at(self, s: float, z: float, o: float = 0) -> Point:
        r = math.sqrt(0.5)
        return self.frame.at(self.u + (s + o) * r, self.v + (s - o) * r, z)

    def tone(self, colour: RGB, k: float = 1) -> RGB:
        return shade(colour, k * (1 + SHADED) / 2)


def _meet(face: Face, plane: Slope, z: float) -> float:
    """How far out of a lit wall a plane of roof climbing back over it stands `z` up."""
    _, v0, z0 = plane.origin
    return face.v - v0 - (z - z0) / plane.pitch


def _cross_slopes(
    face: Face, plane: Slope, s0: float, s1: float, edge: float, ze: float, zr: float
) -> tuple[Slope, Slope]:
    """The left and right planes of a small gable roof running back from over a lit wall into
    the main roof `plane`: their eaves `ze` up at `s0` and `s1` along the wall, starting `edge`
    out of it, their ridge `zr` up over the middle, both cut off where they meet the main
    roof."""
    half = (s1 - s0) / 2
    eave_back = edge - _meet(face, plane, ze)
    ridge_back = edge - _meet(face, plane, zr)
    top = ((0.0, half), (ridge_back, half), (eave_back, 0.0))
    pitch = (zr - ze) / half
    left, right = (
        Slope((*face.ground(x, edge), ze), face.inward(), (sign, 0.0), pitch, eave_back, top)
        for x, sign in ((s0, 1.0), (s1, -1.0))
    )
    return left, right


def _arch(face: Face, s: float, half: float, z: float, rise: float, o: float = 0) -> list[Point]:
    """The points of an arch `half` wide either side of `s` along a wall, springing from `z`
    and rising `rise` to its crown: a segment of a circle, or a half circle when `rise` is
    `half`, from its left foot to its right."""
    r = (half * half + rise * rise) / (2 * rise)
    zc = z + rise - r
    t0 = math.asin(min(1.0, half / r))
    turns = [-t0 + 2 * t0 * k / 12 for k in range(13)]
    return [face.at(s + r * math.sin(t), zc + r * math.cos(t), o) for t in turns]


def _gauged_arch(p: Painter, face: Face, s: float, z: float, wide: float, brick: RGB) -> None:
    """A low segmental arch of gauged brick springing from `z` over an opening `wide` across
    centred `s` along a wall, its joints fanning out round it."""
    half, rise, deep = wide / 2 + 0.08, 0.2, 0.26
    r = (half * half + rise * rise) / (2 * rise)
    zc = z + rise - r
    t0 = math.asin(half / r)
    turns = [-t0 + 2 * t0 * k / 8 for k in range(9)]

    def at(t: float, reach: float) -> Point:
        return face.at(s + reach * math.sin(t), zc + reach * math.cos(t))

    p.polygon(
        [at(t, r) for t in turns] + [at(t, r + deep) for t in reversed(turns)], face.tone(brick)
    )
    for t in turns[1:-1]:
        _bar(p, at(t, r), at(t, r + deep), 0.03 * METRE, face.tone(brick, 0.8))


def _sash(
    p: Painter, face: Face, s: float, z0: float, z1: float, wide: float, wall: RGB, white: RGB
) -> None:
    """A white sash window of two panes over two on a stone sill, under a segmental arch of
    buff gauged brick."""
    curtain = CURTAINS[round(s * 5 + z0 * 7) % len(CURTAINS)]
    _casement(p, face, s, z0, z1, wide, wall, white, bars="sash", sill=STEP, curtain=curtain)
    _gauged_arch(p, face, s, z1, wide, BUFF)


def _canted_bay(
    p: Painter,
    f: Frame,
    face: Face,
    s: float,
    wide: float,
    out: float,
    floors: tuple[tuple[float, float], ...],
    top: float,
    plan: TenementLook,
    wall: RGB,
) -> None:
    """A bay window of three sides jutting `out` from a lit wall, centred `s` along it and `wide`
    across at the wall, its cheeks canted at 45 degrees: painted white, it stands on a stepped
    corbel and rises past every floor up to `top`, a sash window in each side on every floor,
    from `z0` to `z1` in `floors`, over a sunk panel, a moulded ledge round it at every floor,
    and a square entablature on brackets over it."""
    s0, s1 = s - wide / 2, s + wide / 2
    white = plan.dressing
    base = floors[0][0] - 0.6

    def sides(o: float) -> tuple[Face, float, Slant, float]:
        front = Face(f, face.u + s0 + o, face.v - o, True)
        cheek = Slant(f, face.u + s1 - o, face.v - o, True)
        return front, wide - 2 * o, cheek, o * math.sqrt(2)

    for k, (z0, z1) in enumerate(((base - 0.75, base - 0.5), (base - 0.5, base - 0.25))):
        front, long, cheek, slant = sides(out * (0.4 + 0.3 * k))
        _pane(p, front, 0, long, z0, z1, white, k=0.9)
        _pane(p, cheek, 0, slant, z0, z1, white, k=0.9)
    front, long, cheek, slant = sides(out)
    _pane(p, front, 0, long, base - 0.25, top, white)
    _pane(p, cheek, 0, slant, base - 0.25, top, white)
    _shadow(p, face, s1, s1 + 0.35, base - 0.75, top, 0.18)
    for z0, z1 in floors:
        for side, length, glass in ((front, long, long - 0.36), (cheek, slant, slant - 0.3)):
            _pane(p, side, 0.12, length - 0.12, base + 0.1, z0 - 0.2, white, k=0.86)
            _casement(p, side, length / 2, z0, z1, glass, white, white, bars="sash", sill=None)
            _pane(p, side, 0.14, length - 0.14, z1 + 0.1, z1 + 0.3, white, k=0.9)
        base = z1 + 0.55
    for z in [z0 - 0.6 for z0, _ in floors[1:]] + [top]:
        _ledge(p, front, -0.04, long + 0.04, z, 0.08, 0.14, white)
        _ledge(p, cheek, 0, slant + 0.04, z, 0.08, 0.14, white)
    _hall(
        p, f, face.jut(s0 - 0.05, s1 + 0.05, out + 0.08), top, top + 0.4, white, shade(white, 1.04)
    )
    front = face.moved(out + 0.08)
    a = front.at
    for x in (s0 + 0.05, s1 - 0.05):
        p.polygon(
            [a(x - 0.12, top), a(x + 0.12, top), a(x + 0.04, top - 0.55), a(x - 0.04, top - 0.55)],
            front.tone(white, 0.92),
        )


def _bay_gable(
    p: Painter,
    f: Frame,
    face: Face,
    plane: Slope,
    s: float,
    wide: float,
    out: float,
    base: float,
    wall: RGB,
    white: RGB,
    tiles: RGB,
    rng: random.Random,
) -> None:
    """The gable over a bay window, standing out over the eaves of a slate roof from the bay's
    front `out` from a lit wall: brick with a small arched window, its slates running back into
    the main roof, a white bargeboard up its verges and a finial over its apex."""
    over, pitch = 0.2, 1.6
    half = wide / 2
    s0, s1 = s - half, s + half
    ze = base + 0.1
    zr = ze + (half + over) * pitch
    edge = out + over
    hidden, shown = _cross_slopes(face, plane, s0 - over, s1 + over, edge, ze, zr)
    _roof_plane(p, f, hidden, shade(tiles, 0.84), "slate", rng)
    front = Face(f, face.u + s0, face.v - out, True)
    zw = ze + over * pitch
    gable = Wall(front, wide, zw, zr - 0.08)
    p.polygon(
        [front.at(*c) for c in ((0, base), (wide, base), (wide, zw), (half, zr - 0.08), (0, zw))],
        wall,
    )
    _brickwork(p, gable, base, zr, wall, rng)
    _casement(p, front, half, base + 0.3, base + 1.25, 0.62, wall, white, bars="sash", sill=STEP)
    _gauged_arch(p, front, half, base + 1.25, 0.62, BUFF)
    a = face.at
    p.polygon(
        [
            a(s1, base, out),
            a(s1, zw, out),
            a(s1, zw, _meet(face, plane, zw)),
            a(s1, base, _meet(face, plane, base)),
        ],
        shade(wall, SHADED),
    )
    _roof_plane(p, f, shown, shade(tiles, 0.88), "slate", rng)
    verge = [
        (*face.ground(s0 - over, edge), ze),
        (*face.ground(s, edge), zr),
        (*face.ground(s1 + over, edge), ze),
    ]
    _band(p, f, verge, 0.26, white)
    _band(p, f, [(u, v, z - 0.2) for u, v, z in verge], 0.06, shade(white, 0.7))
    tip = face.at(s, zr, edge)
    _bar(p, tip, (tip[0], tip[1] - 0.75 * METRE), 0.09 * METRE, white)
    _bar(p, (tip[0], tip[1] + 0.1 * METRE), (tip[0], tip[1] + 0.55 * METRE), 0.08 * METRE, white)


def _pot_row(
    p: Painter, f: Frame, u0: float, u1: float, v: float, z: float, count: int, rng: random.Random
) -> None:
    """A row of tall round clay chimney pots along a stack's top from `u0` to `u1`, `v` back,
    each its own height, a touch tapered, with a flared rim round its dark mouth."""
    m = METRE
    for k in range(count):
        x, y = f.at(u0 + (u1 - u0) * (k + 0.5) / count, v, z)
        r, tall = 0.15 * m, rng.uniform(0.55, 0.9) * m
        p.polygon(
            [(x - r, y), (x + r, y), (x + r * 0.8, y - tall), (x - r * 0.8, y - tall)], TERRACOTTA
        )
        p.polygon(
            [(x + r * 0.3, y), (x + r, y), (x + r * 0.8, y - tall), (x + r * 0.25, y - tall)],
            shade(TERRACOTTA, 0.74),
        )
        rim = y - tall
        p.polygon(
            [(x - r, rim), (x + r, rim), (x + r, rim - 0.12 * m), (x - r, rim - 0.12 * m)],
            shade(TERRACOTTA, 1.1),
        )
        p.blob(
            x - r * 0.8,
            rim - 0.12 * m - r * 0.4,
            x + r * 0.8,
            rim - 0.12 * m + r * 0.4,
            (44, 34, 32),
        )


def _victorian(
    p: Painter, f: Frame, plan: TenementLook, wall: RGB, roof: RGB, rng: random.Random
) -> None:
    """A Victorian corner house of red brick: a shop on the corner, its glazed door in a corner
    cut back under the floors over it, which stand on a cast-iron column, its fascia carried
    round the corner; above it bands of buff brick, white sash windows under gauged arches and
    two white bay windows stacked up its front, each to a gable of its own in the slate roof,
    and tall chimney stacks crowded with pots."""
    high, shop, cut = TENEMENT_HIGH, 4.1, 1.6
    across = cut * math.sqrt(2)
    white = plan.dressing
    lit, side = Face(f, 0, 0, True), Face(f, SIDE, 0, False)
    corner = Slant(f, SIDE - cut, 0, True)
    p.glaze([f.at(SIDE - cut, 0), f.at(SIDE, 0), f.at(SIDE, cut)], (20, 18, 30), 0.25)
    _pane(p, lit, 0, SIDE - cut, 0, shop, wall)
    _pane(p, side, cut, SIDE, 0, shop, wall)
    _pane(p, corner, 0, across, 0, shop, wall, k=0.8)
    _brickwork(p, Wall(lit, SIDE - cut, shop), 0.3, shop, wall, rng)
    _brickwork(p, Wall(Face(f, SIDE, cut, False), SIDE - cut, shop), 0.3, shop, wall, rng)
    _pane(p, lit, 0, SIDE - cut, 0, 0.3, PLINTH)
    _pane(p, side, cut, SIDE, 0, 0.3, PLINTH)
    _pane(p, corner, 0, across, 0, 0.3, PLINTH, k=0.8)
    _door(p, lit, 0.8, 0.9, 0.15, 2.4, wall, (40, 52, 86), white, fanlight=True)
    _sash(p, side, 6.4, 1.0, 2.9, 0.95, wall, white)
    _shop_window(p, lit, 1.65, 6.25, plan, rng)
    _shop_window(p, side, 1.85, 4.4, plan, rng)
    _door(p, corner, across / 2, 1.0, 0.3, 2.4, plan.shop, plan.shop, plan.shop, glazed=True)
    _pane(p, corner, across / 2 - 0.6, across / 2 + 0.6, 2.8, 3.0, plan.shop)
    _pane(p, corner, across / 2 - 0.5, across / 2 + 0.5, 2.84, 2.96, shade(WINDOW, 1.2))
    for face, s0, s1 in ((lit, 1.5, 6.3), (corner, 0.1, across - 0.1), (side, 1.7, 4.5)):
        _fascia(p, face, s0, s1, plan, rng)
    for face, x in ((lit, 1.45), (side, 4.6)):
        _pane(p, face, x - 0.13, x + 0.13, 0.3, 3.0, plan.shop, k=1.1)
        _hall(p, f, face.jut(x - 0.14, x + 0.14, 0.24), 2.9, 3.8, plan.shop, shade(plan.shop, 1.3))
    _shadow(p, corner, 0, across, 2.6, shop, 0.3)
    m, u, v = METRE, SIDE - 0.14, 0.14
    _hall(p, f, (u - 0.13, u + 0.13, v - 0.13, v + 0.13), 0, 0.3, CAST_IRON, shade(CAST_IRON, 1.3))
    _bar(p, f.at(u, v, 0.3), f.at(u, v, shop - 0.3), 0.15 * m, CAST_IRON)
    _bar(p, f.at(u, v, 0.4), f.at(u, v, shop - 0.45), 0.04 * m, shade(CAST_IRON, 1.7))
    _hall(p, f, (u - 0.17, u + 0.14, v - 0.14, v + 0.17), shop - 0.3, shop, CAST_IRON)
    _striped(p, lit, 1.6, 6.25, 2.95, 1.0, plan.awning)
    _striped(p, side, 1.8, 4.45, 2.95, 0.95, plan.awning)
    lit, side = _hall(p, f, (0, SIDE, 0, SIDE), shop, high, wall)
    floors = ((4.75, 6.5), (7.75, 9.45), (10.7, 12.0))
    for face in (lit, side):
        _brickwork(p, Wall(face, SIDE, high), shop, high, wall, rng)
        _pane(p, face, 0, SIDE, shop, shop + 0.3, BUFF)
        for z in (7.15, 10.15, high - 0.25):
            _pane(p, face, 0, SIDE, z - 0.2, z, BUFF)
        _quoins(p, face, SIDE, shop + 0.3, high - 0.45, BUFF)
        s = 0.2
        while s < SIDE - 0.2:
            _pane(p, face, s, s + 0.14, high - 0.62, high - 0.45, wall, k=1.12)
            s += 0.28
        for z0, z1 in floors:
            for s in (3.75,) if face.lit else (1.6, 4.0, 6.4):
                _sash(p, face, s, z0, z1, 0.66 if face.lit else 0.95, wall, white)
    _downpipe(p, lit, 0.2, high - 0.1, 0.4)
    rise, lift, inset, eave, verge = 4.6, 0.35, 2.6, 0.45, 0.15
    k = (rise - lift) / (SIDE / 2)
    end_pitch = (rise - lift) / inset
    g = eave * k / end_pitch
    ze = high + lift - eave * k
    run, deep, wide = SIDE + verge + g, SIDE / 2 + eave, SIDE + 2 * eave
    front = Slope(
        (-verge, -eave, ze),
        (1, 0),
        (0, 1),
        k,
        run,
        ((0.0, deep), (run - inset - g, deep), (run, 0.0)),
    )
    back = Slope(
        (SIDE + g, SIDE + eave, ze),
        (-1, 0),
        (0, -1),
        k,
        run,
        ((0.0, 0.0), (inset + g, deep), (run, deep)),
    )
    hip = Slope(
        (SIDE + g, -eave, ze),
        (0, 1),
        (-1, 0),
        end_pitch,
        wide,
        ((0.0, 0.0), (deep, inset + g), (wide, 0.0)),
    )
    _roof_plane(p, f, back, shade(roof, 0.62), "slate", rng)
    _roof_plane(p, f, front, roof, "slate", rng)
    _roof_plane(p, f, hip, shade(roof, SHADED), "slate", rng)
    _caps(p, f, front, RIDGE_TILE)
    ridge = high + rise
    u = 0.0
    while u < SIDE - inset - 0.1:
        a, b = f.at(u, SIDE / 2, ridge + 0.12), f.at(u, SIDE / 2, ridge + 0.4)
        _bar(p, a, b, 0.08 * METRE, RIDGE_TILE)
        p.blob(
            b[0] - 0.07 * METRE,
            b[1] - 0.07 * METRE,
            b[0] + 0.07 * METRE,
            b[1] + 0.07 * METRE,
            shade(RIDGE_TILE, 1.15),
        )
        u += 0.4
    _gutter(p, f, front, white, 1)
    _gutter(p, f, hip, white, SHADED)
    for s in (1.95, 5.55):
        _canted_bay(p, f, lit, s, 2.3, 0.55, floors, high, plan, wall)
        _bay_gable(p, f, lit, front, s, 2.3, 0.63, high + 0.4, wall, white, roof, rng)
    roofs = Roof((front, back, hip))
    for u0, u1, pots in ((0.05, 1.55, 4), (4.0, 5.1, 3)):
        _stack(p, f, roofs, (u0, u1, 3.6, 4.4), ridge + 1.2, wall)
        _pot_row(p, f, u0, u1, 4.0, ridge + 1.2, pots, rng)


LIMESTONE: RGB = (208, 198, 178)

WHITE_PAINT: RGB = (244, 244, 238)

BARK: RGB = (104, 84, 68)

BOUGAINVILLEA: tuple[RGB, ...] = (
    (156, 24, 98),
    (188, 34, 122),
    (212, 48, 144),
    (172, 44, 150),
    (226, 74, 160),
)

BOUGAINVILLEA_LIGHT: RGB = (246, 138, 200)

BOUGAINVILLEA_LEAF: tuple[RGB, ...] = ((50, 88, 42), (68, 112, 52))


def _paned(p: Painter, face: Face, s: float, z0: float, z1: float, wide: float, wall: RGB) -> None:
    """A white window of two casements, each of three small panes over each other."""
    _casement(p, face, s, z0, z1, wide, wall, WHITE_PAINT, bars="none", sill=None)
    g0, g1 = s - wide / 2 + 0.17, s + wide / 2 - 0.08
    h0, h1 = z0 + 0.08, z1 - 0.12
    _rod(p, face, (s + 0.04, h0), (s + 0.04, h1), 0.08, WHITE_PAINT)
    for k in (1, 2):
        z = h0 + (h1 - h0) * k / 3
        _rod(p, face, (g0, z), (g1, z), 0.05, WHITE_PAINT)


def _timber_storey(
    p: Painter, face: Face, length: float, z0: float, z1: float, axes: tuple[float, ...], beam: RGB
) -> None:
    """The timber frame of one storey of a wall from `z0` to `z1`, `length` along it: a sill
    and a head beam, posts at its ends and either side of every window centred at `axes`, rails
    under and over the windows with a cross of braces under each, and braces climbing from the
    sill in the wide panels between the windows."""
    t = 0.15
    _pane(p, face, 0, length, z0, z0 + 0.24, beam)
    _pane(p, face, 0, length, z1 - 0.2, z1, beam)
    low, high = z0 + 0.85, z0 + 2.52
    posts = [t / 2, length - t / 2]
    for s in axes:
        posts += [s - 0.62, s + 0.62]
        _rod(p, face, (s - 0.62, low), (s + 0.62, low), t, beam)
        _rod(p, face, (s - 0.62, high), (s + 0.62, high), t, beam)
        for a, b in ((s - 0.62, s + 0.62), (s + 0.62, s - 0.62)):
            _rod(p, face, (a, z0 + 0.24), (b, low), t * 0.7, beam)
    for s in posts:
        _rod(p, face, (s, z0 + 0.2), (s, z1 - 0.15), t, beam)
    for a, b in pairwise(sorted(posts)):
        if b - a > 1.2:
            mid = (a + b) / 2
            _rod(p, face, (a, z0 + 0.24), (mid, z1 - 0.2), t, beam)
            _rod(p, face, (b, z0 + 0.24), (mid, z1 - 0.2), t, beam)
        elif b - a > 0.5 and not any(a < s < b for s in axes):
            start, end = (
                ((a, z0 + 0.24), (b, z1 - 0.2))
                if a < length / 2
                else ((b, z0 + 0.24), (a, z1 - 0.2))
            )
            _rod(p, face, start, end, t, beam)


def _jetty_ends(
    p: Painter, f: Frame, lit: Face, side: Face, z: float, reach: float, beam: RGB
) -> None:
    """The ends of the joists carrying a jettied storey, poking out `reach` from the walls
    under it in a row along both street walls, just under its floor `z` up."""
    s = 0.3
    while s < SIDE:
        _hall(p, f, lit.jut(s - 0.07, s + 0.07, reach), z - 0.2, z, beam, shade(beam, 1.25))
        _hall(p, f, side.jut(s - 0.07, s + 0.07, reach), z - 0.2, z, beam, shade(beam, 1.25))
        s += 0.5


def _bloom_heap(p: Painter, x: float, y: float, size: float, rng: random.Random) -> None:
    """A heap of bougainvillea bracts round (x, y): dark leaves and shadow under it, lumps of
    magenta and purple of every shade over them, and a few lit ones on top."""
    m = METRE * size
    for _ in range(2):
        dx, dy = rng.uniform(-0.25, 0.25) * m, rng.uniform(-0.05, 0.2) * m
        r = rng.uniform(0.18, 0.26) * m
        p.blob(
            x + dx - r,
            y + dy - r * 0.8,
            x + dx + r,
            y + dy + r * 0.8,
            rng.choice(BOUGAINVILLEA_LEAF),
        )
    for _ in range(3):
        dx, dy = rng.uniform(-0.25, 0.25) * m, rng.uniform(-0.15, 0.15) * m
        r = rng.uniform(0.12, 0.2) * m
        p.blob(x + dx - r, y + dy - r, x + dx + r, y + dy + r, BOUGAINVILLEA[0])
    for _ in range(5):
        dx, dy = rng.uniform(-0.28, 0.28) * m, rng.uniform(-0.25, 0.12) * m
        r = rng.uniform(0.07, 0.13) * m
        tone = rng.choice(BOUGAINVILLEA[1:])
        p.blob(x + dx - r, y + dy - r, x + dx + r, y + dy + r, tone)
    for _ in range(rng.choice((1, 1, 2))):
        dx, dy = rng.uniform(-0.22, 0.05) * m, rng.uniform(-0.25, -0.05) * m
        r = 0.06 * m
        p.blob(x + dx - r, y + dy - r, x + dx + r, y + dy + r, BOUGAINVILLEA_LIGHT)


def _bougainvillea(
    p: Painter,
    at: Callable[[float, float], Point],
    rng: random.Random,
) -> None:
    """A bougainvillea grown up a house from a bed by the pavement: a gnarled trunk of three
    stems twisted round each other climbing the wall at its left end, and from it woody arms
    reaching along the beams in sagging arcs, heaped all along with bracts of magenta and purple
    that droop in sprays from them and spill over the top of the wall. `at` gives where on the
    screen a point `s` along the house's front and `z` up it stands on its wall."""
    m = METRE
    x, y = at(0.4, 0.0)
    p.blob(x - 0.55 * m, y - 0.2 * m, x + 0.5 * m, y + 0.25 * m, (88, 72, 56))
    for k, wide in enumerate((0.22, 0.18, 0.14)):
        strand = [
            (0.4 + 0.09 * math.sin(z * 2.4 + k * 2.1), z) for z in [0.3 * i for i in range(16)]
        ]
        for a, b in pairwise(strand):
            _bar(p, at(*a), at(*b), wide * m, shade(BARK, 0.85 + 0.12 * k))
            _bar(p, at(a[0] - 0.02, a[1]), at(b[0] - 0.02, b[1]), wide * 0.3 * m, shade(BARK, 1.3))
    for s0, z0 in ((0.3, 0.15), (0.5, 0.1), (0.35, 1.6), (0.46, 3.1)):
        x, y = at(s0, z0)
        p.blob(x - 0.1 * m, y - 0.08 * m, x + 0.1 * m, y + 0.08 * m, shade(BARK, 0.7))
    for _ in range(4):
        x, y = at(rng.uniform(0.1, 0.8), rng.uniform(0.0, 0.3))
        p.blob(x - 0.12 * m, y - 0.1 * m, x + 0.12 * m, y + 0.1 * m, rng.choice(BOUGAINVILLEA_LEAF))

    def swags(s0: float, s1: float, z: float, sag: float, count: int) -> list[tuple[float, float]]:
        steps = 6 * count
        return [
            (s0 + (s1 - s0) * k / steps, z - sag * abs(math.sin(math.pi * k * count / steps)))
            for k in range(steps + 1)
        ]

    climb = [(0.45, 4.4), (0.55, 5.6), (0.48, 7.0), (0.7, 8.4), (0.6, 9.8), (0.85, 11.2)]
    climb += [(1.0, 12.6), (1.25, 13.5)]
    arms = [
        climb,
        [(0.45, 4.4), (1.1, 4.05), (1.9, 3.9), (2.7, 4.05)],
        [(0.5, 5.8), (1.0, 6.75), *swags(1.0, 6.6, 6.9, 0.5, 3)],
        [(0.6, 9.4), (1.0, 9.95), *swags(1.0, 5.4, 10.0, 0.45, 2)],
        [(1.25, 13.5), *swags(1.25, 5.2, 13.62, 0.2, 2)],
        [(1.6, 13.6), (1.85, 14.5), (2.2, 15.3), (2.7, 15.8)],
        [(0.85, 11.2), (1.5, 11.9), (2.3, 12.2)],
    ]
    for arm in arms:
        for a, b in pairwise(arm):
            _bar(p, at(*a), at(*b), 0.07 * m, shade(BARK, 0.9))
    for arm in arms:
        reach = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in pairwise(arm))
        gone = 0.0
        for (s0, z0), (s1, z1) in pairwise(arm):
            long = math.hypot(s1 - s0, z1 - z0)
            steps = max(1, round(long / 0.2))
            for k in range(steps):
                t = (k + rng.random()) / steps
                s, z = s0 + (s1 - s0) * t, z0 + (z1 - z0) * t
                size = rng.uniform(1.3, 1.9) * (1 - 0.3 * (gone + long * t) / reach)
                x, y = at(s + rng.uniform(-0.15, 0.15), z + rng.uniform(-0.12, 0.2))
                _bloom_heap(p, x, y, size, rng)
                if rng.random() < 0.35:
                    drop = rng.uniform(0.5, 1.6)
                    for d in range(1, round(drop / 0.24) + 1):
                        x, y = at(s + rng.uniform(-0.08, 0.08), z - d * 0.24)
                        _bloom_heap(p, x, y, size * (0.85 - d * 0.08), rng)
            gone += long
    for s, z in ((0.45, 4.3), (0.95, 4.6), (0.35, 5.3), (1.5, 13.75), (2.6, 13.8), (0.9, 12.7)):
        x, y = at(s, z)
        _bloom_heap(p, x, y, 2.0, rng)


def _hooded_stack(
    p: Painter,
    f: Frame,
    roof: Roof,
    ground: tuple[float, float, float, float],
    top: float,
    tiles: RGB,
) -> None:
    """A plastered chimney stack under a little pitched hood of tiles that keeps the rain out
    of it, its smoke leaving under the hood's two gables."""
    _stack(p, f, roof, ground, top, (228, 224, 212), cap=shade(tiles, 0.7), courses=False)
    u0, u1, v0, v1 = ground
    um, z0, z1 = (u0 + u1) / 2, top + 0.4, top + 0.75
    u0, u1, v0, v1 = u0 - 0.12, u1 + 0.12, v0 - 0.12, v1 + 0.12
    for u in (u0 + 0.1, u1 - 0.1):
        _bar(p, f.at(u, v0 + 0.1, top + 0.1), f.at(u, v0 + 0.1, z0), 0.06 * METRE, (60, 56, 54))
    p.polygon([f.at(u0, v0, z0), f.at(u1, v0, z0), f.at(um, v0, z1)], (40, 36, 36))
    p.polygon(
        [f.at(um, v0, z1), f.at(u1, v0, z0), f.at(u1, v1, z0), f.at(um, v1, z1)],
        shade(tiles, SHADED),
    )
    p.polygon(
        [f.at(u0, v0, z0), f.at(um, v0, z1), f.at(um, v1, z1), f.at(u0, v1, z0)], shade(tiles, 1.06)
    )


def _eyelid(p: Painter, f: Frame, slope: Slope, a: float, b: float, tiles: RGB) -> None:
    """A little eyebrow vent in a roof `a` along its eave and `b` in from it: its tiles lifted
    over a dark slot in a gentle curve and laid back down into the roof above it."""
    wide, lift = 0.4, 0.2
    turns = [math.pi * k / 8 for k in range(9)]
    arc = []
    for t in turns:
        u, v, z = slope.spot(a + wide * math.cos(t), b + 0.04)
        arc.append(f.at(u, v, z + lift * math.sin(t)))
    base = [f.spot(slope.spot(a + wide, b)), f.spot(slope.spot(a - wide, b))]
    p.polygon(base + arc[::-1], (40, 38, 44))
    back = [
        f.spot(slope.spot(a - wide * 1.5, b + 0.55)),
        f.spot(slope.spot(a + wide * 1.5, b + 0.55)),
    ]
    p.polygon(arc + back[::-1], shade(tiles, 1.08))
    for left, right in pairwise(arc):
        _bar(p, left, right, 0.05 * METRE, shade(tiles, 1.25))


def _timbered(
    p: Painter, f: Frame, plan: TenementLook, wall: RGB, roof: RGB, rng: random.Random
) -> None:
    """A half-timbered town house of three jettied storeys over a ground floor of stone with its
    shops, its plaster pale blue between dark blue posts, rails, braces and crosses,
    white windows of many small panes, a steep gable to the street with a hoist under its apex,
    and over its front a bougainvillea grown from the pavement, heaped with magenta bracts."""
    high = TENEMENT_HIGH
    beam = plan.dressing
    lit, side = _hall(p, f, (0, SIDE, 0, SIDE), 0, 4.0, LIMESTONE)
    for face in (lit, side):
        _pane(p, face, 0, SIDE, 0, 0.3, PLINTH)
        z, row = 0.3, 0
        while z < 3.9:
            _rod(p, face, (0, z), (SIDE, z), 0.04, shade(LIMESTONE, 0.8))
            s = 0.45 if row % 2 else 0.0
            while s < SIDE:
                _rod(p, face, (s, z), (s, min(z + 0.45, 4.0)), 0.04, shade(LIMESTONE, 0.84))
                s += 0.9
            z, row = z + 0.45, row + 1
    for s0, s1 in ((0.85, 3.35), (4.85, 7.6)):
        _shop_window(p, lit, s0, s1, plan, rng)
    _door(p, lit, 4.1, 1.0, 0.3, 2.45, plan.shop, plan.shop, WHITE_PAINT, glazed=True)
    _fascia(p, lit, 0.85, 7.6, plan, rng)
    _steps(p, f, lit, 3.5, 4.7, 0.3, 0.4)
    _shop_window(p, side, 0.45, 2.45, plan, rng)
    _fascia(p, side, 0.45, 2.45, plan, rng)
    for half, tone in ((0.9, shade(LIMESTONE, 0.9)), (0.75, (96, 66, 46))):
        arch = _arch(side, 4.3, half, 2.3, half)[::-1]
        p.polygon([side.at(4.3 + half, 0), *arch, side.at(4.3 - half, 0)], side.tone(tone))
    _rod(p, side, (4.3, 0.05), (4.3, 3.0), 0.05, (60, 44, 34))
    _paned(p, side, 6.6, 1.2, 2.9, 1.0, LIMESTONE)
    for s0, s1 in ((0.85, 3.35), (4.85, 7.6)):
        _striped(p, lit, s0 - 0.05, s1 + 0.05, 2.95, 1.05, plan.awning)
    _striped(p, side, 0.4, 2.5, 2.95, 1.0, plan.awning)
    storeys = ((4.0, 7.1, 0.3), (7.1, 10.2, 0.6), (10.2, high, 0.9))
    below = 0.0
    for z0, z1, j in storeys:
        ground_lit, ground_side = Face(f, 0, -below, True), Face(f, SIDE + below, -below, False)
        _jetty_ends(p, f, ground_lit, ground_side, z0, j - below + 0.02, beam)
        lit, side = _hall(p, f, (0, SIDE + j, -j, SIDE), z0, z1, wall)
        length = SIDE + j
        _timber_storey(p, lit, length, z0, z1, (1.5, 4.25, 7.0), beam)
        _timber_storey(p, side, length, z0, z1, tuple(v + j for v in (1.6, 4.2, 6.8)), beam)
        for face, axes in ((lit, (1.5, 4.25, 7.0)), (side, tuple(v + j for v in (1.6, 4.2, 6.8)))):
            for s in axes:
                _paned(p, face, s, z0 + 0.95, z0 + 2.42, 1.02, wall)
        _ledge(p, lit, 0, length, z0 + 0.24, 0.06, 0.24, beam)
        _ledge(p, side, 0, length, z0 + 0.24, 0.06, 0.24, beam)
        below = j
    top = 1.2
    ground_lit, ground_side = Face(f, 0, -below, True), Face(f, SIDE + below, -below, False)
    _jetty_ends(p, f, ground_lit, ground_side, high, top - below + 0.02, beam)
    length = SIDE + below
    rise, e, verge = 6.3, 0.35, 0.45
    k = rise / (length / 2)
    ze = high - e * k
    deep = length / 2 + e
    run = SIDE + top + verge + e
    right = Slope(
        (length + e, -top - verge, ze), (0, 1), (-1, 0), k, run, ((0.0, deep), (run, deep))
    )
    left = Slope((-e, SIDE + e, ze), (0, -1), (1, 0), k, run, ((0.0, deep), (run, deep)))
    _roof_plane(p, f, left, shade(roof, 0.84), "plain", rng)
    _roof_plane(p, f, right, shade(roof, SHADED), "plain", rng)
    _caps(p, f, right, shade(roof, SHADED))
    gable = Face(f, 0, -top, True)
    cheek = Face(f, length, -top, False)
    _pane(p, cheek, 0, top - below, high, high + 0.3, beam)
    zt = high + rise
    p.polygon([gable.at(0, high), gable.at(length, high), gable.at(length / 2, zt)], wall)
    mid = length / 2
    _pane(p, gable, 0, length, high, high + 0.24, beam)
    for z in (high + 2.55, high + 4.6):
        lo = mid * (z - high) / rise
        _pane(p, gable, lo, length - lo, z - 0.2, z, beam)
    for z0, z1, wide, axes in (
        (0.75, 2.0, 0.9, (-2.15, 0.0, 2.15)),
        (2.95, 3.9, 0.75, (-0.95, 0.95)),
    ):
        for s in (mid + x for x in axes):
            for post in (s - wide / 2 - 0.12, s + wide / 2 + 0.12):
                _rod(p, gable, (post, high + z0 - 0.5), (post, high + z1 + 0.25), 0.17, beam)
            _paned(p, gable, s, high + z0, high + z1, wide, wall)
    for sign in (-1, 1):
        _rod(
            p, gable, (mid + sign * 3.3, high + 0.24), (mid + sign * 2.75, high + 2.35), 0.17, beam
        )
        _rod(p, gable, (mid + sign * 1.6, high + 2.55), (mid + sign * 1.55, high + 4.4), 0.17, beam)
    _rod(p, gable, (mid, high + 4.6), (mid, zt - 0.2), 0.17, beam)
    _verge_shadow(p, Wall(gable, length, high, zt))
    _strip(p, f, right, 0, verge, shade(roof, SHADED))
    _band(
        p,
        f,
        [(-e, -top - verge, ze), (mid, -top - verge, zt), (length + e, -top - verge, ze)],
        0.3,
        beam,
    )
    _bar(p, gable.at(mid, zt - 1.1), gable.at(mid, zt - 1.1, 1.0), 0.2 * METRE, beam)
    hook = gable.at(mid, zt - 1.15, 0.95)
    _bar(p, hook, (hook[0], hook[1] + 0.7 * METRE), 0.04 * METRE, IRON)
    for a, b in ((2.4, 1.5), (4.8, 1.5), (7.2, 1.5), (3.6, 3.2), (6.0, 3.2)):
        _eyelid(p, f, right, a, b, shade(roof, SHADED))
    roofs = Roof((right, left))
    _hooded_stack(p, f, roofs, (5.6, 6.3, 4.6, 5.2), zt - 0.8, roof)

    def at(s: float, z: float) -> Point:
        reach = (
            0.0 if z < 4.0 else 0.3 if z < 7.1 else 0.6 if z < 10.2 else 0.9 if z < high else top
        )
        return f.at(s, -reach - 0.15, z)

    _bougainvillea(p, at, rng)


OCHRE_GLAZE: RGB = (204, 172, 82)

PLINTH_GRANITE: RGB = (110, 112, 116)


def _glazed(p: Painter, f: Frame, slope: Slope, colour: RGB, pattern: RGB) -> None:
    """Glazed tiles laid in a lattice of diamonds of `pattern` over a plane of roof of `colour`,
    as on the roofs of the Art Nouveau, with a sheen of light along every other course."""
    across = math.hypot(1, slope.pitch)
    step, width = 0.26 / across, 0.3
    rows = int(max(b for _, b in slope.top) / step)
    for row in range(rows):
        b0, b1 = row * step, (row + 1) * step
        lo, hi = slope.span(b1)
        for col in range(math.ceil(lo / width), math.floor(hi / width)):
            if (col + row) % 9 and (col - row) % 9:
                continue
            a = col * width
            corners = [(a, b0), (a + width, b0), (a + width, b1), (a, b1)]
            p.polygon([f.spot(slope.spot(*c)) for c in corners], pattern)
        if row % 2 and hi - lo > 0.2:
            _bar(
                p,
                f.spot(slope.spot(lo, b1 - step * 0.3)),
                f.spot(slope.spot(hi, b1 - step * 0.3)),
                0.04 * METRE,
                shade(colour, 1.35),
            )


def _arched_window(
    p: Painter,
    face: Face,
    s: float,
    z0: float,
    z1: float,
    wide: float,
    rise: float,
    wall: RGB,
    trim: RGB,
    surround: RGB,
) -> None:
    """A tall window `wide` across centred `s` along a wall from `z0` up to the crown of its
    arched head at `z1`, the arch rising `rise`: a moulded surround, the reveal, a painted frame,
    the glass with the sky in it, a mullion and a transom at the arch's springing, and a sill."""
    half = wide / 2
    spring = z1 - rise
    a = face.at

    def opening(grow: float, o: float = 0) -> list[Point]:
        return [
            a(s - half - grow, z0 - grow, o),
            a(s + half + grow, z0 - grow, o),
            *_arch(face, s, half + grow, spring, rise + grow * 0.4, o)[::-1],
        ]

    p.polygon(opening(0.16), face.tone(surround))
    p.polygon(opening(0), face.tone(shade(wall, 0.56)))
    inset = 0.09
    glass = [
        a(s - half + inset, z0 + 0.08),
        a(s + half - inset, z0 + 0.08),
        *_arch(face, s, half - inset, spring, max(0.05, rise - inset))[::-1],
    ]
    p.polygon(opening(-0.02), face.tone(trim))
    p.polygon(glass, face.tone(WINDOW))
    crown = z1 - inset
    p.polygon(
        [a(s - half + inset, crown - 0.1), a(s, crown), a(s - half + inset, spring - 0.5)],
        face.tone(shade(WINDOW, 1.55)),
    )
    _rod(p, face, (s, z0 + 0.08), (s, crown), 0.07, trim)
    _rod(p, face, (s - half + inset, spring), (s + half - inset, spring), 0.07, trim)
    for t in (-0.6, 0.6):
        _rod(
            p,
            face,
            (s, spring),
            (s + (half - inset) * math.sin(t), spring + rise * math.cos(t) * 0.9),
            0.05,
            trim,
        )
    _ledge(p, face, s - half - 0.1, s + half + 0.1, z0 + 0.02, 0.14, 0.08, surround)


def _tile_strip(
    p: Painter,
    face: Face,
    s0: float,
    s1: float,
    z0: float,
    z1: float,
    frame: RGB,
    tiles: tuple[RGB, ...],
    rng: random.Random,
) -> None:
    """A strip of glazed green tiles set into a wall from `s0` to `s1` along it and `z0` to `z1`
    up it in a moulded frame of `frame`, two tiles across, each its own green, ending at its top in a gilt
    flower on a stem."""
    _pane(p, face, s0 - 0.06, s1 + 0.06, z0 - 0.06, z1 + 0.06, frame)
    size = (s1 - s0) / 2
    z, row = z0, 0
    while z + size <= z1 + 0.01:
        for col in range(2):
            x = s0 + col * size
            tone = shade(tiles[(row + col) % 2], rng.uniform(0.94, 1.06))
            _pane(p, face, x + 0.015, x + size - 0.015, z + 0.015, z + size - 0.015, tone)
        z, row = z + size, row + 1
    mid = (s0 + s1) / 2
    _rod(p, face, (mid, z1 + 0.06), (mid, z1 + 0.5), 0.05, tiles[2])
    for side in (-1, 1):
        _rod(p, face, (mid, z1 + 0.2), (mid + side * 0.2, z1 + 0.4), 0.05, tiles[2])
    x, y = face.at(mid, z1 + 0.62)
    r = 0.14 * METRE
    p.blob(x - r, y - r, x + r, y + r, face.tone(GILT))
    p.blob(x - r * 0.4, y - r * 0.4, x + r * 0.4, y + r * 0.4, face.tone((170, 110, 40)))


def _majolica_frieze(
    p: Painter, face: Face, z0: float, z1: float, moulding: RGB, tiles: tuple[RGB, ...]
) -> None:
    """A frieze of glazed tiles along the top of a wall between two mouldings, set with
    gilt sunflowers on curling stems."""
    _pane(p, face, 0, SIDE, z0, z1, tiles[0])
    mid = (z0 + z1) / 2
    s = 0.45
    while s < SIDE - 0.2:
        _rod(p, face, (s - 0.32, mid - 0.15), (s - 0.1, mid + 0.05), 0.05, tiles[1])
        _rod(p, face, (s + 0.1, mid - 0.05), (s + 0.32, mid + 0.15), 0.05, tiles[1])
        x, y = face.at(s, mid)
        r = (z1 - z0) * 0.3 * METRE
        p.blob(x - r, y - r, x + r, y + r, face.tone(GILT))
        p.blob(x - r * 0.45, y - r * 0.45, x + r * 0.45, y + r * 0.45, face.tone((150, 96, 40)))
        s += 0.8
    for z in (z0, z1):
        _rod(p, face, (0, z), (SIDE, z), 0.08, moulding)


def _bowed_balcony(
    p: Painter,
    face: Face,
    s: float,
    half: float,
    out: float,
    z: float,
    dressing: RGB,
    flower: RGB,
    rng: random.Random,
) -> None:
    """A balcony bowing out from a lit wall in half an ellipse, `half` either side of `s` and
    `out` from the wall, on a moulded slab carried on two curved brackets, with a railing of
    wrought iron curling in whiplash scrolls between its bars, and pots of flowers."""
    turns = [math.pi * k / 12 for k in range(13)]

    def curve(zz: float, k: float = 1.0) -> list[Point]:
        return [face.at(s - half * k * math.cos(t), zz, out * k * math.sin(t)) for t in turns]

    for x in (s - half * 0.55, s + half * 0.55):
        reach = out * math.sqrt(1 - 0.55**2)
        p.polygon(
            [
                face.at(x, z - 0.2),
                face.at(x, z - 0.2, reach * 0.95),
                face.at(x, z - 0.5, reach * 0.7),
                face.at(x, z - 0.95, 0.05),
            ],
            shade(dressing, SHADED),
        )
    p.polygon(curve(z) + curve(z - 0.2)[::-1], face.tone(dressing, 0.9))
    p.polygon(curve(z), shade(dressing, 1.04))
    rail = z + 1.0
    bars = curve(z, 0.97)
    tops = curve(rail, 0.97)
    for b, t in zip(bars, tops, strict=True):
        _bar(p, b, t, 0.035 * METRE, IRON)
    for zz, wide in ((z + 0.1, 0.04), (rail, 0.06)):
        for a, b in pairwise(curve(zz, 0.97)):
            _bar(p, a, b, wide * METRE, IRON)
    for k, (t0, t1) in enumerate(pairwise(turns)):
        lo, hi = (z + 0.3, rail - 0.25) if k % 2 else (rail - 0.25, z + 0.3)
        tm = (t0 + t1) / 2
        x0 = s - half * 0.97 * math.cos(t0)
        x1 = s - half * 0.97 * math.cos(t1)
        xm = s - half * 0.97 * math.cos(tm)
        o0, o1, om = (out * 0.97 * math.sin(t) for t in (t0, t1, tm))
        swirl = [face.at(x0, lo, o0), face.at(xm, (lo + hi) / 2 + 0.12, om), face.at(x1, hi, o1)]
        for a, b in pairwise(swirl):
            _bar(p, a, b, 0.035 * METRE, IRON)
        x, y = face.at(xm, z + 0.5, om)
        r = 0.08 * METRE
        p.ellipse(x - r, y - r, x + r, y + r, IRON)
    spots = [
        face.at(s - half * 0.8 * math.cos(t), rail + 0.08, out * 0.8 * math.sin(t))
        for t in turns[2:-1:3]
    ]
    _blooms(p, spots, flower, rng)


def _horseshoe_gate(p: Painter, face: Face, s: float, plan: TenementLook) -> None:
    """A carriage gateway under a horseshoe arch framed in green tiles, its two leaves of dark
    wood under a fan of wrought iron."""
    r, zc = 1.0, 2.55

    def ring(reach: float, o: float = 0) -> list[Point]:
        lo = -math.pi / 7
        return [
            face.at(s + reach * math.cos(t), zc + reach * math.sin(t), o)
            for t in [lo + (math.pi - 2 * lo) * k / 16 for k in range(17)]
        ]

    def opening(reach: float) -> list[Point]:
        foot = reach * math.cos(math.pi / 7)
        return [face.at(s + foot, 0), *ring(reach), face.at(s - foot, 0)]

    p.polygon(opening(r + 0.32), face.tone(plan.tiles[0]))
    p.polygon(opening(r + 0.1), face.tone(plan.dressing))
    p.polygon(opening(r), face.tone((58, 50, 44)))
    p.polygon(opening(r - 0.1), face.tone((92, 64, 44)))
    _pane(p, face, s - r, s + r, 2.2, 2.32, IRON)
    for k in range(1, 8):
        t = math.pi * k / 8
        _rod(
            p,
            face,
            (s, 2.3),
            (s + (r - 0.1) * math.cos(t), zc + (r - 0.1) * math.sin(t)),
            0.04,
            IRON,
        )
    _rod(p, face, (s, 0.05), (s, 2.2), 0.05, (60, 44, 34))
    for z in (0.8, 1.6):
        _rod(p, face, (s - 0.8, z), (s + 0.8, z), 0.04, (60, 44, 34))


def _secession_gable(
    p: Painter,
    f: Frame,
    face: Face,
    plane: Slope,
    plan: TenementLook,
    wall: RGB,
    tiles: RGB,
    rng: random.Random,
) -> None:
    """A curved gable of the Art Nouveau over the middle of a lit wall, rising from the cornice
    in two scrolled ears and a sweep to a round top edged in green tiles and crowned with a gilt
    sun on a spike: a roof of its own runs back behind it into the main one, and it is lit by a
    great round-headed window in a band of glazed tiles under a fan of gilt rays."""
    high = TENEMENT_HIGH
    s0, mid = 1.25, SIDE / 2
    ear, sweep = high + 1.6, high + 3.3
    left, right = _cross_slopes(
        face, plane, s0 + 0.3, SIDE - s0 - 0.3, -0.1, high + 1.4, high + 4.5
    )
    for slope, tone in ((left, 0.84), (right, SHADED)):
        _roof_plane(p, f, slope, shade(tiles, tone), "plain", rng)
        _glazed(p, f, slope, shade(tiles, tone), shade(OCHRE_GLAZE, tone))
    r = mid - s0 - 0.8
    half = [
        (s0, high),
        (s0, ear - 0.25),
        (s0 - 0.3, ear),
        (s0 - 0.25, ear + 0.35),
        (s0 + 0.05, ear + 0.4),
        (s0 + 0.35, ear + 0.75),
        (s0 + 0.65, sweep - 0.4),
        (s0 + 0.8, sweep),
    ]
    half += [
        (mid - r * math.cos(t), sweep + r * math.sin(t))
        for t in [math.pi / 2 * k / 8 for k in range(1, 9)]
    ]
    outline = half + [(2 * mid - x, z) for x, z in reversed(half[:-1])]
    for a, b in pairwise(outline):
        p.polygon(
            [face.at(*a), face.at(*b), face.at(*b, -0.4), face.at(*a, -0.4)],
            shade(wall, 0.92),
        )
    p.polygon([face.at(x, z) for x, z in outline], face.tone(wall))
    for a, b in pairwise(outline[1:-1]):
        _bar(p, face.at(*a, 0.03), face.at(*b, 0.03), 0.2 * METRE, face.tone(plan.tiles[0]))
    top = sweep + r
    for k in range(9):
        t = math.pi * (k + 0.5) / 9
        _rod(
            p,
            face,
            (mid + 1.3 * math.cos(t), high + 2.4 + 1.3 * math.sin(t)),
            (mid + (r - 0.15) * math.cos(t), sweep + (r - 0.15) * math.sin(t)),
            0.06,
            GILT,
        )
    arch = [
        face.at(mid - 1.25, high + 0.35),
        face.at(mid + 1.25, high + 0.35),
        *_arch(face, mid, 1.25, high + 2.4, 1.25)[::-1],
    ]
    p.polygon(arch, face.tone(plan.tiles[1]))
    _arched_window(
        p, face, mid, high + 0.6, high + 3.4, 1.9, 0.95, wall, plan.dressing, plan.dressing
    )
    tip = face.at(mid, top + 0.1, 0.05)
    _bar(p, tip, (tip[0], tip[1] - 1.0 * METRE), 0.07 * METRE, GILT)
    x, y = tip[0], tip[1] - 0.55 * METRE
    rr = 0.26 * METRE
    p.blob(x - rr, y - rr, x + rr, y + rr, GILT)
    p.blob(x - rr * 0.5, y - rr * 0.5, x + rr * 0.5, y + rr * 0.5, shade(GILT, 1.1))


def _secession(
    p: Painter, f: Frame, plan: TenementLook, wall: RGB, roof: RGB, rng: random.Random
) -> None:
    """An Art Nouveau town house: shops in a rusticated ground floor, a gateway under a
    horseshoe arch, tall windows under segmental arches and round-headed ones at the top,
    strips of majolica between them rising to gilt flowers, bowed balconies of
    whiplash ironwork, a frieze of tiles and gilt sunflowers under the eaves, a high hipped
    roof of glazed tiles in a lattice of ochre, and over the front a curved gable round a
    great round-headed window."""
    high = TENEMENT_HIGH
    d = plan.dressing
    lit, side = _hall(p, f, (0, SIDE, 0, SIDE), 0, high, wall)
    stone = shade(wall, 0.95)
    for face in (lit, side):
        _pane(p, face, 0, SIDE, 0, 4.1, stone)
        _rustication(p, face, 0.3, 3.95, stone)
        _pane(p, face, 0, SIDE, 0, 0.3, PLINTH_GRANITE)
        _ledge(p, face, -0.02, SIDE + 0.02, 4.15, 0.16, 0.24, d)
        for z in (7.15, 10.15):
            _ledge(p, face, 0, SIDE, z, 0.08, 0.1, d)
        for x in (2.72, 5.28):
            _tile_strip(p, face, x - 0.18, x + 0.18, 4.5, 11.6, d, plan.tiles, rng)
        for s in (1.45, 4.0, 6.55):
            balcony = face.lit and s == 4.0
            for z0, z1 in ((4.75, 6.6), (7.75, 9.5)):
                if balcony:
                    _arched_window(p, face, s, z0 - 0.55, z1, 1.15, 0.3, wall, d, d)
                else:
                    _pane(p, face, s - 0.6, s + 0.6, z0 - 0.6, z0 - 0.15, d, k=0.94)
                    _pane(p, face, s - 0.45, s + 0.45, z0 - 0.5, z0 - 0.25, plan.tiles[1])
                    _arched_window(p, face, s, z0, z1, 1.1, 0.3, wall, d, d)
            _arched_window(p, face, s, 10.6, 12.15, 1.0, 0.5, wall, d, d)
        _majolica_frieze(p, face, high - 0.95, high - 0.3, d, plan.tiles)
    for s0, s1 in ((0.45, 3.25), (4.75, 7.55)):
        _shop_window(p, lit, s0, s1, plan, rng)
    _door(p, lit, 4.0, 1.05, 0.3, 2.45, plan.shop, plan.shop, plan.shop, glazed=True)
    _pane(p, lit, 3.42, 4.58, 2.82, 3.0, plan.shop)
    _fascia(p, lit, 0.45, 7.55, plan, rng)
    _steps(p, f, lit, 3.35, 4.65, 0.3, 0.4, PLINTH_GRANITE)
    _shop_window(p, side, 0.45, 2.45, plan, rng)
    _fascia(p, side, 0.45, 2.45, plan, rng)
    _horseshoe_gate(p, side, 4.35, plan)
    _arched_window(p, side, 6.65, 1.2, 3.2, 0.95, 0.47, stone, d, d)
    for s0, s1 in ((0.45, 3.25), (4.75, 7.55)):
        _striped(p, lit, s0 - 0.05, s1 + 0.05, 2.95, 1.05, plan.awning)
    _striped(p, side, 0.4, 2.5, 2.95, 1.0, plan.awning)
    for z in (4.15, 7.15):
        _bowed_balcony(p, lit, 4.0, 1.0, 0.75, z, d, plan.flower, rng)
    _downpipe(p, lit, 0.2, high - 0.2, 0.45)
    front, back, right, left = _hip_slopes(high, 4.9, 0.3, 2.2, 0.5)
    for slope, tone in ((back, 0.62), (left, 0.8), (front, 1.0), (right, SHADED)):
        _roof_plane(p, f, slope, shade(roof, tone), "plain", rng)
        _glazed(p, f, slope, shade(roof, tone), shade(OCHRE_GLAZE, tone))
    _caps(p, f, front, shade(roof, 0.9))
    _gutter(p, f, front, d, 1)
    _gutter(p, f, right, d, SHADED)
    roofs = Roof((front, back, right, left))
    _secession_gable(p, f, lit, front, plan, wall, roof, rng)
    for u, v in ((1.2, 4.6), (6.4, 4.6)):
        _stack(
            p,
            f,
            roofs,
            (u - 0.4, u + 0.4, v - 0.3, v + 0.3),
            high + 5.6,
            d,
            cap=plan.tiles[2],
            courses=False,
        )


def _stucco_house(
    p: Painter, f: Frame, plan: TenementLook, wall: RGB, roof: RGB, rng: random.Random
) -> None:
    """A stuccoed town house: a shop along its ground floor under striped awnings, a carriage
    gateway to its yard, stucco dressings round three axes of windows on every floor, a balcony
    on the first, a deep cornice and a roof of its own form."""
    lit, side = _hall(p, f, (0, SIDE, 0, SIDE), 0, TENEMENT_HIGH, wall)
    _town_walls(p, f, lit, side, plan, wall, rng)
    _shops(p, f, lit, side, plan, wall, rng)
    _iron_balcony(p, f, lit, 2.85, 5.15, 4.15, 0.85, plan.dressing)
    spots = [lit.at(3.0 + 0.32 * k, 5.2, 0.74) for k in range(7)]
    _blooms(p, spots, plan.flower, rng)
    if plan.roof == "turret":
        _iron_balcony(p, f, side, 3.2, 4.8, 7.15, 0.7, plan.dressing)
    _hanging_sign(p, side, 0.35, 4.6, plan)
    _bracket_lamp(p, lit, 0.3, 4.7)
    _cornice(p, f, lit, side, TENEMENT_HIGH, plan.dressing)
    _downpipe(p, lit, 0.2, TENEMENT_HIGH - 0.2, 0.3)
    TENEMENT_ROOFS_BY_FORM[plan.roof](p, f, plan, wall, roof, rng)


TENEMENT_HOUSES_BY_FORM = {
    "timber": _timbered,
    "secession": _secession,
    "victorian": _victorian,
}
