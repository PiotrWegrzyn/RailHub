"""The electronics plant, small, big and mega, modelled in metres like the homes (parts.METRE): a
post-war works of the 1950s and 60s that makes radios and televisions from copper and chemicals,
a long modernist block of white render and pale brick in a concrete frame with ribbon windows
and a flat roof, a glazed stair tower, and a north-light assembly hall with a sawtooth roof.

What tells it from every other works is a slim lattice radio test mast on its roof, carrying the
aerials its sets are tried on, and cartons of television and radio sets stacked at its loading
dock for the lorry.

The small one is a factory block of two storeys with its sawtooth assembly hall behind, a few
staff cars before it and a lorry at the dock. The big one is a works: a longer block of three
storeys, a wider hall, a research block of glass on stilts and a taller mast standing on the
ground beside it. The mega one is a great electronics campus: a tall slab of offices crowned by
the test mast, long laboratory wings, two sawtooth halls, a reflecting pool before the entrance,
lawns left to the grass and a car park full of the cars of the day."""

import math
import random
from collections.abc import Callable, Sequence
from itertools import pairwise

from PIL import Image, ImageDraw, ImageFilter

from railroads.ui.pixel.art.aircraft import _air_dot, _air_eye, _air_lit, _air_normal
from railroads.ui.pixel.art.arms_and_rails import _clip, _face, _round
from railroads.ui.pixel.art.grounds import lay, lay_ground
from railroads.ui.pixel.art.homes import Face, Frame, Wall, _brickwork, _hall, _ledge, _pane, _rod
from railroads.ui.pixel.art.painter import LEAVES, RGB, TRUNK, Painter, Sprite, shade
from railroads.ui.pixel.art.parts import METRE, _bar

type P3 = tuple[float, float, float]
type Local = Callable[[float, float, float], P3]

M = METRE

EL_RENDER: RGB = (236, 233, 224)
EL_BRICK: RGB = (214, 194, 156)
EL_CONCRETE: RGB = (204, 202, 194)
EL_COPING: RGB = (220, 218, 210)
EL_FELT: RGB = (104, 102, 100)
EL_CHIPPINGS: RGB = (148, 142, 130)
EL_GLASS: RGB = (56, 70, 90)
EL_SKY: RGB = (150, 178, 198)
EL_MULLION: RGB = (214, 218, 218)
EL_STAIR_GLASS: RGB = (96, 120, 140)
EL_SHEETING: RGB = (178, 178, 170)
EL_NORTH_GLASS: RGB = (150, 186, 204)
EL_GLAZING_BAR: RGB = (84, 92, 98)
EL_BOARD_GREEN: RGB = (40, 104, 70)
EL_COPPER: RGB = (200, 118, 62)
EL_MAST: RGB = (184, 190, 196)
EL_MAST_RED: RGB = (200, 66, 50)
EL_LAMP: RGB = (236, 44, 36)
EL_CARTON: RGB = (190, 154, 106)
EL_TAPE: RGB = (154, 118, 78)
EL_PRINT: RGB = (78, 66, 54)
EL_PALLET: RGB = (176, 144, 98)
EL_DOCK: RGB = (176, 174, 166)
EL_DRUM_WOOD: RGB = (150, 112, 72)
EL_CHEMICAL: RGB = (70, 110, 150)
EL_TYRE: RGB = (30, 30, 34)
EL_CHROME: RGB = (214, 218, 224)
EL_CAB_GLASS: RGB = (58, 70, 86)
EL_SHADOW: RGB = (20, 18, 30)
EL_SKIN: RGB = (226, 184, 152)
EL_OVERALLS: RGB = (66, 92, 132)
EL_LAB_COAT: RGB = (238, 238, 234)
EL_SUIT: RGB = (74, 76, 84)
EL_WATER: RGB = (92, 128, 150)
EL_ROSE: RGB = (214, 70, 80)

# The paints of the staff's cars of the fifties and sixties, the body and the roof above it.
EL_CAR_PAINTS: tuple[tuple[RGB, RGB], ...] = (
    ((88, 160, 160), (236, 232, 214)),
    ((150, 40, 44), (150, 40, 44)),
    ((230, 220, 190), (230, 220, 190)),
    ((70, 96, 140), (226, 224, 214)),
    ((44, 46, 50), (44, 46, 50)),
    ((214, 168, 70), (236, 232, 214)),
    ((112, 136, 98), (112, 136, 98)),
    ((180, 186, 192), (180, 186, 192)),
    ((200, 100, 70), (236, 232, 214)),
    ((96, 66, 70), (96, 66, 70)),
)


# Frame, shadows and solids ------------------------------------------------------------------


def _el_frame(
    width: float, height: float, anchor: tuple[float, float], centre: tuple[float, float]
) -> tuple[Painter, Frame]:
    """A painter `width` by `height` and the frame of metres on it with `centre` (u, v) on its
    anchor."""
    p = Painter(width, height, anchor)
    cu, cv = centre
    return p, Frame(-(cu + cv) * M, -(cu - cv) * M / 2)


def _el_shade(
    p: Painter,
    f: Frame,
    corners: Sequence[tuple[float, float]],
    alpha: float,
    window: Sequence[tuple[float, float]] | None = None,
) -> None:
    """A soft shadow over the ground inside `corners` (u, v), `alpha` deep, its edge blurred,
    kept inside `window` on the screen if given."""
    outline = [f.at(u, v) for u, v in corners]
    if window is not None:
        outline = _clip(outline, list(window))
        if len(outline) < 3:
            return
    mask = Image.new("L", p.image.size, 0)
    ImageDraw.Draw(mask).polygon(p._at(outline), fill=round(255 * alpha))
    overlay = Image.new("RGBA", p.image.size, EL_SHADOW)
    overlay.putalpha(mask.filter(ImageFilter.GaussianBlur(0.5 * M * p._k)))
    p.image.alpha_composite(overlay)


def _el_cast(
    p: Painter,
    f: Frame,
    ground: tuple[float, float, float, float],
    high: float,
    alpha: float,
    window: Sequence[tuple[float, float]] | None = None,
) -> None:
    """The shadow a block on `ground` (u0, u1, v0, v1) `high` metres tall throws over the ground
    beside its shaded wall, away from the light, kept inside `window` if given."""
    u0, u1, v0, v1 = ground
    du, dv = 0.3 * high, 0.55 * high
    corners = [(u0, v0), (u1, v0), (u1 + du, v0 + dv), (u1 + du, v1 + dv), (u1, v1)]
    _el_shade(p, f, corners, alpha, window)


def _el_solid(
    p: Painter,
    f: Frame,
    sections: Sequence[Sequence[P3]],
    colour: RGB,
    gloss: float = 0.0,
    edge: float | None = 0.84,
    ends: RGB | None = None,
    open_ends: bool = False,
) -> None:
    """A convex solid lofted through `sections`, outlines with as many corners each: each face
    turned to the eye lit by the way it faces, its two ends in `ends` unless `open_ends`."""
    every = [q for s in sections for q in s]
    middle = tuple(sum(q[i] for q in every) / len(every) for i in range(3))
    faces = []
    for a, b in pairwise(sections):
        k = len(a)
        faces += [([a[i], a[(i + 1) % k], b[(i + 1) % k], b[i]], colour) for i in range(k)]
    if not open_ends:
        faces += [(list(sections[0]), ends or colour), (list(sections[-1]), ends or colour)]
    for points, fill in faces:
        n = _air_normal(points)
        c = tuple(sum(q[i] for q in points) / len(points) for i in range(3))
        if _air_dot(n, (c[0] - middle[0], c[1] - middle[1], c[2] - middle[2])) < 0:
            n = (-n[0], -n[1], -n[2])
        if _air_dot(n, _air_eye()) <= 1e-6:
            continue
        tone = _air_lit(fill, n, gloss)
        p.polygon([f.at(*q) for q in points], tone, None if edge is None else shade(tone, edge))


def _el_box(
    p: Painter,
    f: Frame,
    u: tuple[float, float],
    v: tuple[float, float],
    z: tuple[float, float],
    colour: RGB,
    top: RGB | None = None,
    edge: float | None = 0.8,
) -> None:
    """A small block on u0..u1, v0..v1 from z0 up to z1, its top in `top` if given."""
    (u0, u1), (v0, v1), (z0, z1) = u, v, z
    ring = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    _face(p, f, [(u0, v0, z0), (u1, v0, z0), (u1, v0, z1), (u0, v0, z1)], colour, edge)
    _face(p, f, [(u1, v0, z0), (u1, v1, z0), (u1, v1, z1), (u1, v0, z1)], colour, edge)
    _face(p, f, [(uu, vv, z1) for uu, vv in ring], top or colour, edge)


def _el_rod(p: Painter, f: Frame, a: P3, b: P3, wide: float, colour: RGB) -> None:
    _bar(p, f.at(*a), f.at(*b), wide * M, colour)


def _el_turned(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    z0: float,
    profile: Sequence[tuple[float, float]],
    colour: RGB,
    cap: RGB | None = None,
    steps: int = 14,
    gloss: float = 0.2,
    open_ends: bool = False,
) -> None:
    """An upright round body on (u, v) from `z0`: `profile` its radius at each height up, its
    ends left open if `open_ends`, as a band round something else."""
    rings = [
        [(u + r * math.cos(t), v + r * math.sin(t), z0 + h) for t in _el_turns(steps)]
        for h, r in profile
    ]
    _el_solid(p, f, rings, colour, gloss, edge=None, ends=cap, open_ends=open_ends)


def _el_turns(steps: int) -> list[float]:
    return [2 * math.pi * k / steps for k in range(steps)]


def _el_lying(
    p: Painter,
    f: Frame,
    centre: P3,
    along: tuple[float, float],
    r: float,
    long: float,
    colour: RGB,
    cap: RGB,
    steps: int = 14,
) -> None:
    """A round body lying on its side, such as a cable drum, its axis along `along` (u, v)."""
    au, av = along
    ends = []
    for s in (-long / 2, long / 2):
        cu, cv, cz = centre[0] + au * s, centre[1] + av * s, centre[2]
        ends.append(
            [
                (cu - av * r * math.cos(t), cv + au * r * math.cos(t), cz + r * math.sin(t))
                for t in _el_turns(steps)
            ]
        )
    _el_solid(p, f, ends, colour, 0.15, edge=None, ends=cap)


# Modern blocks ------------------------------------------------------------------------------


def _el_roof_far(
    p: Painter, f: Frame, ground: tuple[float, float, float, float], top: float, rng: random.Random
) -> None:
    """The far part of a flat roof behind its parapet, drawn before what stands on it: the felt
    sunk under the coping, strewn with chippings, the inner faces of the back and left parapets
    and their coping."""
    u0, u1, v0, v1 = ground
    t, sink = 0.32, 0.5
    felt = top - sink
    a = f.at
    p.polygon(
        [
            a(u0 + t, v0 + t, felt),
            a(u1 - t, v0 + t, felt),
            a(u1 - t, v1 - t, felt),
            a(u0 + t, v1 - t, felt),
        ],
        EL_FELT,
    )
    patches = int((u1 - u0) * (v1 - v0) / 1.5)
    for _ in range(patches):
        u, v = rng.uniform(u0 + t, u1 - t - 0.9), rng.uniform(v0 + t, v1 - t - 0.6)
        p.polygon(
            [a(u, v, felt), a(u + 0.9, v, felt), a(u + 0.9, v + 0.6, felt), a(u, v + 0.6, felt)],
            shade(EL_FELT, rng.choice((0.94, 0.97, 1.04, 1.07))),
        )
    under = top + 0.08
    p.polygon(
        [
            a(u0 + t, v1 - t, under),
            a(u1 - t, v1 - t, under),
            a(u1 - t, v1 - t, felt),
            a(u0 + t, v1 - t, felt),
        ],
        shade(EL_COPING, 0.88),
    )
    p.polygon(
        [
            a(u0 + t, v0 + t, under),
            a(u0 + t, v1 - t, under),
            a(u0 + t, v1 - t, felt),
            a(u0 + t, v0 + t, felt),
        ],
        shade(EL_COPING, 0.72),
    )
    p.polygon(
        [a(u0, v1 - t, top), a(u1, v1 - t, top), a(u1, v1, top), a(u0, v1, top)],
        shade(EL_COPING, 1.04),
    )
    p.polygon(
        [a(u0, v0, top), a(u0 + t, v0, top), a(u0 + t, v1, top), a(u0, v1, top)],
        shade(EL_COPING, 1.04),
    )


def _el_roof_near(
    p: Painter, f: Frame, ground: tuple[float, float, float, float], top: float
) -> None:
    """The coping along the near two parapets of a flat roof, lit on top, its lip overhanging."""
    u0, u1, v0, v1 = ground
    t, o = 0.32, 0.08
    a = f.at
    p.polygon(
        [
            a(u0 - o, v0 - o, top),
            a(u1 + o, v0 - o, top),
            a(u1 - t, v0 + t, top),
            a(u0, v0 + t, top),
        ],
        shade(EL_COPING, 1.08),
    )
    p.polygon(
        [a(u1 + o, v0 - o, top), a(u1 + o, v1, top), a(u1 - t, v1, top), a(u1 - t, v0 + t, top)],
        shade(EL_COPING, 1.02),
    )
    p.polygon(
        [
            a(u0 - o, v0 - o, top),
            a(u1 + o, v0 - o, top),
            a(u1 + o, v0 - o, top - 0.22),
            a(u0 - o, v0 - o, top - 0.22),
        ],
        EL_COPING,
    )
    p.polygon(
        [
            a(u1 + o, v0 - o, top),
            a(u1 + o, v1, top),
            a(u1 + o, v1, top - 0.22),
            a(u1 + o, v0 - o, top - 0.22),
        ],
        shade(EL_COPING, 0.78),
    )


def _el_ribbon(
    p: Painter, face: Face, s0: float, s1: float, z0: float, z1: float, pane: float = 1.05
) -> None:
    """A band of steel windows from `s0` to `s1` along a wall and `z0` to `z1` up it: dark glass
    catching the sky, a light mullion every `pane` metres and a transom over the opening
    lights."""
    _pane(p, face, s0, s1, z0, z1, EL_MULLION)
    _pane(p, face, s0 + 0.06, s1 - 0.06, z0 + 0.06, z1 - 0.06, EL_GLASS)
    count = max(1, round((s1 - s0) / pane))
    a = face.at
    for k in range(count):
        t0 = s0 + (s1 - s0) * k / count
        t1 = s0 + (s1 - s0) * (k + 1) / count
        p.polygon(
            [
                a(t0 + 0.06, z1 - 0.06),
                a(t0 + (t1 - t0) * 0.75, z1 - 0.06),
                a(t0 + 0.06, z0 + (z1 - z0) * 0.25),
            ],
            face.tone(shade(EL_GLASS, 1.45)),
        )
        if k:
            _rod(p, face, (t0, z0), (t0, z1), 0.07, EL_MULLION)
    _rod(p, face, (s0, z1 - 0.5), (s1, z1 - 0.5), 0.05, EL_MULLION)


def _el_framed_front(
    p: Painter,
    face: Face,
    long: float,
    floors: Sequence[float],
    top: float,
    bays: int,
    spandrel: RGB,
    sill: float = 1.0,
    head: float = 0.5,
) -> None:
    """A long wall in a concrete frame: in every storey starting at `floors` a ribbon of windows
    from bay to bay over a spandrel of `spandrel`, the floor slabs and the columns standing proud
    of the wall between the bays."""
    step = long / bays
    for k, z in enumerate(floors):
        nxt = floors[k + 1] if k + 1 < len(floors) else top - 0.6
        _pane(p, face, 0, long, z, nxt, spandrel)
        for b in range(bays):
            _el_ribbon(p, face, b * step + 0.3, (b + 1) * step - 0.3, z + sill, nxt - head)
        _ledge(p, face, 0, long, nxt - head + 0.02, 0.06, 0.05, EL_COPING)
    for z in floors[1:]:
        _pane(p, face, 0, long, z - 0.32, z + 0.05, EL_CONCRETE, o=0.1)
    _pane(p, face, 0, long, top - 0.6, top, EL_CONCRETE, o=0.1)
    for b in range(bays + 1):
        s = b * step
        lo, hi = max(0.0, s - 0.24), min(long, s + 0.24)
        _pane(p, face, lo, hi, 0, top - 0.6, EL_CONCRETE, o=0.12)
        _pane(p, face, lo, lo + 0.06, 0, top - 0.6, EL_CONCRETE, o=0.12, k=1.08)


def _el_brick_end(
    p: Painter, face: Face, deep: float, top: float, rng: random.Random, floors: Sequence[float]
) -> None:
    """A blind end wall of pale brick between the concrete frame, a slab edge at each floor."""
    _pane(p, face, 0, deep, 0, top, EL_BRICK)
    _brickwork(p, Wall(face, deep, top), 0.5, top - 0.6, EL_BRICK, rng)
    for z in floors[1:]:
        _pane(p, face, 0, deep, z - 0.32, z + 0.05, EL_CONCRETE, o=0.1)
    _pane(p, face, 0, deep, top - 0.6, top, EL_CONCRETE, o=0.1)
    for s in (0.0, deep):
        lo, hi = max(0.0, s - 0.24), min(deep, s + 0.24)
        _pane(p, face, lo, hi, 0, top - 0.6, EL_CONCRETE, o=0.12)


def _el_plinth(p: Painter, face: Face, long: float) -> None:
    _pane(p, face, 0, long, 0, 0.45, shade(EL_CONCRETE, 0.62))


def _el_block(
    p: Painter,
    f: Frame,
    ground: tuple[float, float, float, float],
    floors: Sequence[float],
    top: float,
    bays: int,
    rng: random.Random,
    on_roof: Callable[[float], None] | None = None,
    spandrel: RGB = EL_RENDER,
    along: bool = True,
) -> tuple[Face, Face]:
    """A block of the fifties on `ground` (u0, u1, v0, v1): its long wall, the lit one if it runs
    `along` u, else its shaded one, framed in concrete with ribbon windows in each of its storeys
    at `floors`, its end of pale brick, a flat roof behind a coping `top` high with `on_roof`
    given the height of its felt. Returns its lit wall and its shaded one."""
    u0, u1, v0, v1 = ground
    _el_roof_far(p, f, ground, top, rng)
    if on_roof is not None:
        on_roof(top - 0.5)
    lit, end = _hall(p, f, ground, 0, top, EL_RENDER)
    framed, blind = ((lit, u1 - u0), (end, v1 - v0)) if along else ((end, v1 - v0), (lit, u1 - u0))
    _el_framed_front(p, framed[0], framed[1], floors, top, bays, spandrel)
    _el_brick_end(p, blind[0], blind[1], top, rng, floors)
    for face, long in ((lit, u1 - u0), (end, v1 - v0)):
        _el_plinth(p, face, long)
    _el_roof_near(p, f, ground, top)
    return lit, end


def _el_stair_tower(
    p: Painter,
    f: Frame,
    ground: tuple[float, float, float, float],
    floors: Sequence[float],
    top: float,
) -> tuple[Face, Face]:
    """A glazed stair tower rising over the roof: a curtain of glass on its lit face showing the
    flights and landings inside, its side of pale brick, under a thin projecting roof slab."""
    u0, u1, v0, v1 = ground
    lit, side = _hall(p, f, ground, 0, top, EL_RENDER, shade(EL_FELT, 1.1))
    wide, deep = u1 - u0, v1 - v0
    _pane(p, side, 0, deep, 0, top, EL_BRICK)
    _pane(p, side, deep * 0.35, deep * 0.65, 1.0, top - 1.2, EL_GLASS)
    _pane(p, lit, 0, wide, 0, top, EL_CONCRETE)
    _pane(p, lit, 0.25, wide - 0.25, 0.4, top - 0.55, EL_STAIR_GLASS)
    flights = list(floors) + [top - 0.6]
    inner = shade(EL_STAIR_GLASS, 0.72)
    for z, nxt in pairwise(flights):
        mid = (z + nxt) / 2
        _rod(p, lit, (0.5, z + 0.2), (wide - 0.6, mid), 0.32, inner)
        _rod(p, lit, (wide - 0.6, mid), (0.5, nxt), 0.32, shade(inner, 0.85))
        _rod(p, lit, (wide - 1.2, mid), (wide - 0.3, mid), 0.14, shade(EL_CONCRETE, 0.7))
    a = lit.at
    p.polygon(
        [a(0.3, top - 0.6), a(wide * 0.55, top - 0.6), a(0.3, top * 0.45)],
        lit.tone(shade(EL_STAIR_GLASS, 1.25)),
    )
    s = 0.25
    while s < wide - 0.2:
        _rod(p, lit, (s, 0.4), (s, top - 0.55), 0.06, EL_MULLION)
        s += 0.85
    z = 0.4
    while z < top - 0.6:
        _rod(p, lit, (0.25, z), (wide - 0.25, z), 0.06, EL_MULLION)
        z += 1.2
    _ledge(p, lit, -0.15, wide + 0.15, top, 0.25, 0.2, EL_COPING)
    _ledge(p, side, -0.15, deep + 0.15, top, 0.25, 0.2, EL_COPING)
    return lit, side


def _el_canopy(
    p: Painter, face: Face, s0: float, s1: float, z: float, out: float, posts: bool = True
) -> None:
    """A thin flat canopy of concrete over a door, `out` metres out from the wall, on two slim
    steel posts."""
    a = face.at
    if posts:
        for s in (s0 + 0.2, s1 - 0.2):
            _bar(p, a(s, 0, out - 0.2), a(s, z, out - 0.2), 0.09 * M, (70, 72, 76))
    p.polygon([a(s0, z, 0), a(s1, z, 0), a(s1, z, out), a(s0, z, out)], shade(EL_COPING, 1.06))
    p.polygon(
        [a(s0, z, out), a(s1, z, out), a(s1, z - 0.22, out), a(s0, z - 0.22, out)],
        face.tone(EL_COPING, 0.9),
    )
    p.polygon(
        [a(s1, z, 0), a(s1, z, out), a(s1, z - 0.22, out), a(s1, z - 0.22, 0)],
        shade(EL_COPING, 0.72),
    )


def _el_entrance(p: Painter, face: Face, s: float, wide: float, tall: float = 2.6) -> None:
    """A pair of glazed doors in a frame of circuit-board green, under a fanlight."""
    _pane(p, face, s - wide / 2 - 0.12, s + wide / 2 + 0.12, 0, tall + 0.7, EL_BOARD_GREEN)
    _pane(p, face, s - wide / 2, s + wide / 2, 0.05, tall, (48, 58, 70))
    _pane(p, face, s - wide / 2, s + wide / 2, tall + 0.12, tall + 0.6, EL_GLASS)
    _rod(p, face, (s, 0.05), (s, tall), 0.08, EL_BOARD_GREEN)
    for side in (-1, 1):
        _rod(p, face, (s + side * 0.2, 1.0), (s + side * 0.2, 1.4), 0.05, EL_CHROME)


# The north-light hall -------------------------------------------------------------------------


def _el_sawtooth(
    p: Painter,
    f: Frame,
    ground: tuple[float, float, float, float],
    high: float,
    teeth: int,
    rise: float,
    rng: random.Random,
) -> tuple[Face, Face]:
    """An assembly hall of pale brick under a sawtooth roof of grey sheeting, its north lights
    of patent glazing facing the shaded side; its lit wall stepping up into a tooth under each.
    Returns its lit wall and its end."""
    u0, u1, v0, v1 = ground
    w = (u1 - u0) / teeth
    for k in range(teeth):
        ua, ub = u0 + k * w, u0 + (k + 1) * w
        slope = [(ua, v0, high), (ub, v0, high + rise), (ub, v1, high + rise), (ua, v1, high)]
        _face(p, f, slope, EL_SHEETING, None)
        for t in range(1, 7):
            uu = ua + (ub - ua) * t / 7
            zz = high + rise * t / 7
            _el_rod(p, f, (uu, v0, zz), (uu, v1, zz), 0.05, shade(EL_SHEETING, 0.9))
        vv = v0 + 0.6
        while vv < v1:
            _el_rod(p, f, (ua, vv, high), (ub, vv, high + rise), 0.04, shade(EL_SHEETING, 0.86))
            vv += 0.55
        glass = [(ub, v0, high), (ub, v1, high), (ub, v1, high + rise), (ub, v0, high + rise)]
        _face(p, f, glass, EL_GLAZING_BAR, None)
        inner = [
            (ub, v0 + 0.1, high + 0.12),
            (ub, v1 - 0.1, high + 0.12),
            (ub, v1 - 0.1, high + rise - 0.1),
            (ub, v0 + 0.1, high + rise - 0.1),
        ]
        _face(p, f, inner, EL_NORTH_GLASS, None)
        vv = v0 + 0.9
        while vv < v1 - 0.2:
            _el_rod(p, f, (ub, vv, high + 0.1), (ub, vv, high + rise - 0.1), 0.05, EL_GLAZING_BAR)
            vv += 0.9
        _el_rod(
            p,
            f,
            (ub, v0, high + rise + 0.05),
            (ub, v1, high + rise + 0.05),
            0.12,
            shade(EL_SHEETING, 1.1),
        )
    lit = Face(f, u0, v0, True)
    end = Face(f, u1, v0, False)
    outline = [(0.0, 0.0), (u1 - u0, 0.0), (u1 - u0, high + rise)]
    for k in range(teeth - 1, 0, -1):
        outline += [(k * w, high), (k * w, high + rise)]
    outline.append((0.0, high))
    p.polygon([lit.at(s, z) for s, z in outline], lit.tone(EL_BRICK))
    for k in range(teeth):
        sub = Face(f, u0 + k * w, v0, True)
        _brickwork(p, Wall(sub, w, high), 0.5, high, EL_BRICK, rng)
        _rod(p, sub, (0, high), (w, high + rise), 0.18, EL_COPING)
    p.polygon(
        [end.at(0, 0), end.at(v1 - v0, 0), end.at(v1 - v0, high), end.at(0, high)],
        end.tone(EL_BRICK),
    )
    _brickwork(p, Wall(end, v1 - v0, high), 0.5, high, EL_BRICK, rng)
    _el_plinth(p, lit, u1 - u0)
    _el_plinth(p, end, v1 - v0)
    _ledge(p, end, 0, v1 - v0, high + 0.05, 0.1, 0.18, EL_COPING)
    return lit, end


def _el_high_windows(p: Painter, face: Face, s0: float, s1: float, z0: float, z1: float) -> None:
    """A band of high windows along a hall's wall, in square steel lights."""
    _el_ribbon(p, face, s0, s1, z0, z1, 1.2)


def _el_shutter(p: Painter, face: Face, s: float, wide: float, tall: float, z0: float = 0) -> None:
    """A steel roller shutter in a concrete surround, its slats picked out."""
    _pane(p, face, s - wide / 2 - 0.2, s + wide / 2 + 0.2, z0, z0 + tall + 0.3, EL_CONCRETE)
    _pane(p, face, s - wide / 2, s + wide / 2, z0, z0 + tall, EL_BOARD_GREEN)
    z = z0 + 0.25
    while z < z0 + tall:
        _rod(p, face, (s - wide / 2, z), (s + wide / 2, z), 0.04, shade(EL_BOARD_GREEN, 0.75))
        z += 0.3
    _pane(
        p, face, s - wide / 2, s + wide / 2, z0 + tall - 0.35, z0 + tall, shade(EL_BOARD_GREEN, 0.8)
    )


def _el_dock(
    p: Painter, f: Frame, face: Face, s0: float, s1: float, out: float, high: float = 1.2
) -> None:
    """A raised loading dock of concrete along the foot of a wall, `out` metres deep, its edge
    faced with a black rubber buffer at each bay."""
    (ua, va), (ub, vb) = face.ground(s0), face.ground(s1)
    if face.lit:
        u, v = (ua, ub), (va - out, va)
    else:
        u, v = (ua, ua + out), (va, vb)
    _el_box(p, f, u, v, (0, high), EL_DOCK, shade(EL_DOCK, 1.08), 0.82)


# The test mast --------------------------------------------------------------------------------


def _el_mast(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    z0: float,
    tall: float,
    foot: float,
    head: float,
    banded: int = 0,
    dish: bool = False,
) -> None:
    """A slim square lattice mast of galvanised steel standing at (u, v) from `z0`, `foot` wide
    at its foot and `head` at its top, braced in crossed diagonals, its top `banded` panels in
    red and white, carrying the aerials sets are tried on: an H aerial, a yagi, a dipole and, if
    `dish`, a small dish, with a red lamp on top."""
    panel = max(1.2, (foot + head) * 0.75)
    count = max(2, round(tall / panel))
    heights = [z0 + tall * k / count for k in range(count + 1)]

    def half(z: float) -> float:
        return (foot + (head - foot) * (z - z0) / tall) / 2

    def leg(su: int, sv: int, z: float) -> P3:
        h = half(z)
        return (u + su * h, v + sv * h, z)

    def colour(k: int, base: RGB) -> RGB:
        if banded and k >= count - banded:
            return EL_MAST_RED if (count - k) % 2 else (236, 234, 228)
        return base

    back = shade(EL_MAST, 0.7)
    for corners in (((-1, 1), (1, 1)), ((-1, -1), (-1, 1))):
        (a1, b1), (a2, b2) = corners
        for k, (za, zb) in enumerate(pairwise(heights)):
            c = shade(colour(k, back), 0.85)
            _el_rod(p, f, leg(a1, b1, za), leg(a2, b2, zb), 0.05, c)
            _el_rod(p, f, leg(a2, b2, za), leg(a1, b1, zb), 0.05, c)
    _el_rod(p, f, leg(-1, 1, z0), leg(-1, 1, z0 + tall), 0.11, back)
    for corners, tone in ((((-1, -1), (1, -1)), 1.0), (((1, -1), (1, 1)), 0.78)):
        (a1, b1), (a2, b2) = corners
        for k, (za, zb) in enumerate(pairwise(heights)):
            c = shade(colour(k, EL_MAST), tone)
            _el_rod(p, f, leg(a1, b1, za), leg(a2, b2, zb), 0.055, c)
            _el_rod(p, f, leg(a2, b2, za), leg(a1, b1, zb), 0.055, c)
            _el_rod(p, f, leg(a1, b1, zb), leg(a2, b2, zb), 0.06, c)
    for su, sv in ((-1, -1), (1, -1), (1, 1)):
        for k, (za, zb) in enumerate(pairwise(heights)):
            c = colour(k, EL_MAST)
            tone = 1.0 if su < 0 else 0.86
            _el_rod(p, f, leg(su, sv, za), leg(su, sv, zb), 0.12, shade(c, tone))
    top = z0 + tall
    _el_rod(p, f, (u, v, top), (u, v, top + 2.4), 0.08, EL_MAST)
    hz = top + 0.9
    _el_rod(p, f, (u - 0.9, v, hz), (u + 0.9, v, hz), 0.06, EL_MAST)
    for du in (-0.9, 0.9):
        _el_rod(p, f, (u + du, v, hz - 0.8), (u + du, v, hz + 0.8), 0.06, EL_MAST)
    yz = top + 2.1
    _el_rod(p, f, (u - 0.2, v - 0.2, yz), (u - 0.2, v - 2.2, yz), 0.06, EL_MAST)
    for k in range(5):
        vv = v - 0.4 - 0.45 * k
        hw = 0.55 - 0.05 * k
        _el_rod(p, f, (u - 0.2 - hw, vv, yz), (u - 0.2 + hw, vv, yz), 0.045, EL_MAST)
    _el_rod(
        p,
        f,
        (u + head / 2, v - head / 2, top - 1.2),
        (u + head / 2 + 1.0, v - head / 2, top - 1.2),
        0.05,
        EL_MAST,
    )
    _el_rod(
        p,
        f,
        (u + head / 2 + 1.0, v - head / 2, top - 2.0),
        (u + head / 2 + 1.0, v - head / 2, top - 0.4),
        0.05,
        EL_MAST,
    )
    if dish:
        centre = (u + head / 2 + 0.3, v - head / 2 - 0.3, top - 2.6)
        rim = _round(centre, (0.7, 0.7, 0.0), (0.0, 0.0, 1.0), 0.75, 16)
        p.polygon([f.at(*q) for q in rim], (226, 228, 230), (150, 154, 160))
        inner = _round(centre, (0.7, 0.7, 0.0), (0.0, 0.0, 1.0), 0.5, 12)
        p.polygon([f.at(*q) for q in inner], (200, 204, 210))
        _el_rod(p, f, centre, (centre[0] + 0.6, centre[1] - 0.6, centre[2]), 0.05, EL_MAST)
    x, y = f.at(u, v, top + 2.5)
    p.blob(x - 0.16 * M, y - 0.16 * M, x + 0.16 * M, y + 0.16 * M, EL_LAMP)


# Goods, cars and people -----------------------------------------------------------------------


def _el_carton(
    p: Painter, f: Frame, u: float, v: float, z: float, size: tuple[float, float, float], tv: bool
) -> None:
    """A carton of kraft board, taped across its top, a set's outline printed on its side."""
    a, b, h = size
    _el_box(p, f, (u, u + a), (v, v + b), (z, z + h), EL_CARTON, shade(EL_CARTON, 1.1), 0.78)
    _el_rod(p, f, (u + a / 2, v, z + h), (u + a / 2, v + b, z + h), 0.08, EL_TAPE)
    face = Face(f, u, v, True)
    if tv:
        _pane(p, face, a * 0.22, a * 0.78, z + h * 0.28, z + h * 0.74, EL_PRINT)
        _pane(p, face, a * 0.28, a * 0.62, z + h * 0.36, z + h * 0.66, shade(EL_CARTON, 0.92))
    else:
        _pane(p, face, a * 0.2, a * 0.8, z + h * 0.32, z + h * 0.64, EL_PRINT)
        _pane(p, face, a * 0.26, a * 0.46, z + h * 0.4, z + h * 0.56, shade(EL_CARTON, 0.92))


def _el_pallet(
    p: Painter, f: Frame, u: float, v: float, z: float, layers: int, tv: bool, rng: random.Random
) -> None:
    """A wooden pallet of cartons stacked `layers` high, two by two."""
    _el_box(p, f, (u, u + 1.2), (v, v + 1.0), (z, z + 0.15), EL_PALLET, shade(EL_PALLET, 1.08), 0.7)
    size = (0.58, 0.48, 0.52) if tv else (0.58, 0.48, 0.34)
    for layer in range(layers):
        zz = z + 0.15 + layer * size[2]
        for du in (0.0, 0.6):
            for dv in (0.5, 0.0):
                if layer == layers - 1 and rng.random() < 0.25:
                    continue
                _el_carton(p, f, u + du + 0.01, v + dv + 0.01, zz, size, tv)


def _el_drum(
    p: Painter, f: Frame, u: float, v: float, r: float, along: tuple[float, float]
) -> None:
    """A wooden cable drum of copper wire lying on its rim: two flanges of planks round a reel
    wound bright with copper."""
    au, av = along
    e1 = (-av, au, 0.0)
    half = r * 0.55
    ends = [(u + au * s, v + av * s, r) for s in (-half, half)]
    if _air_dot((au, av, 0.0), _air_eye()) > 0:
        far, near, out = ends[0], ends[1], (au, av, 0.0)
    else:
        far, near, out = ends[1], ends[0], (-au, -av, 0.0)
    wood = _air_lit(EL_DRUM_WOOD, out)
    p.polygon([f.at(*q) for q in _round(far, e1, (0.0, 0.0, 1.0), r, 18)], shade(wood, 0.8))
    _el_lying(p, f, (u, v, r), along, r * 0.66, 2 * half, EL_COPPER, shade(EL_COPPER, 1.1))
    for k in range(1, 5):
        c = (u + au * (-half + 2 * half * k / 5), v + av * (-half + 2 * half * k / 5), r)
        ring = _round(c, e1, (0.0, 0.0, 1.0), r * 0.66, 18)
        top = [q for q in ring if q[2] > r + r * 0.2]
        if len(top) > 1:
            p.line([f.at(*q) for q in top], shade(EL_COPPER, 0.82))
    p.polygon([f.at(*q) for q in _round(near, e1, (0.0, 0.0, 1.0), r, 18)], wood, shade(wood, 0.7))
    p.polygon(
        [f.at(*q) for q in _round(near, e1, (0.0, 0.0, 1.0), r * 0.82, 18)], shade(wood, 0.94)
    )
    p.polygon([f.at(*q) for q in _round(near, e1, (0.0, 0.0, 1.0), r * 0.16, 10)], (52, 44, 36))
    for k in range(3):
        t = math.pi * k / 3
        a = (
            near[0] + e1[0] * r * 0.8 * math.cos(t),
            near[1] + e1[1] * r * 0.8 * math.cos(t),
            near[2] + r * 0.8 * math.sin(t),
        )
        b = (
            near[0] - e1[0] * r * 0.8 * math.cos(t),
            near[1] - e1[1] * r * 0.8 * math.cos(t),
            near[2] - r * 0.8 * math.sin(t),
        )
        _el_rod(p, f, a, b, 0.03, shade(wood, 0.8))


def _el_barrel(p: Painter, f: Frame, u: float, v: float, colour: RGB) -> None:
    """A steel drum of chemicals standing upright, a band round its middle."""
    _el_turned(p, f, u, v, 0, [(0.0, 0.3), (0.9, 0.3)], colour, shade(colour, 1.15), 12, 0.3)
    _el_turned(p, f, u, v, 0.42, [(0.0, 0.31), (0.06, 0.31)], shade(colour, 0.8), None, 12, 0.0)


def _el_car_frame(u: float, v: float, z: float, heading: float) -> Local:
    """Local metres of a car at (u, v, z) facing `heading` (0 along u, a quarter turn along
    -v): `a` forward, `w` to its left, `h` up."""
    ca, sa = math.cos(heading), math.sin(heading)

    def at(a: float, w: float, h: float) -> P3:
        return (u + a * ca - w * sa, v - a * sa - w * ca, z + h)

    return at


def _el_wheels(
    p: Painter,
    f: Frame,
    at: Local,
    axles: Sequence[float],
    track: float,
    r: float,
    heading: float,
    near: bool,
) -> None:
    """The wheels on the side of a car turned to the eye if `near`, else on its far side."""
    shown = 1.0 if math.cos(heading) - math.sin(heading) > 0 else -1.0
    w = track * (shown if near else -shown)
    e1 = (math.cos(heading), -math.sin(heading), 0.0)
    for a in axles:
        p.polygon([f.at(*q) for q in _round(at(a, w, r), e1, (0.0, 0.0, 1.0), r, 14)], EL_TYRE)
        if near:
            hub = _round(at(a, w * 1.03, r), e1, (0.0, 0.0, 1.0), r * 0.55, 10)
            p.polygon([f.at(*q) for q in hub], (196, 200, 206))


def _el_car(
    p: Painter, f: Frame, u: float, v: float, heading: float, paint: tuple[RGB, RGB]
) -> None:
    """A saloon of the fifties at (u, v): a slab-sided body with rounded ends and a chrome grille,
    a glasshouse with thin pillars under a roof, two-tone if its roof is painted apart."""
    body, roof = paint
    at = _el_car_frame(u, v, 0.0, heading)

    def section(a: float, hw: float, low: float, high: float, r: float) -> list[P3]:
        return [
            at(a, -hw, low),
            at(a, hw, low),
            at(a, hw, high - r),
            at(a, hw - r, high),
            at(a, -hw + r, high),
            at(a, -hw, high - r),
        ]

    _el_wheels(p, f, at, (-1.35, 1.3), 0.7, 0.33, heading, False)
    _el_solid(
        p,
        f,
        [
            section(-2.15, 0.76, 0.28, 0.82, 0.2),
            section(-1.9, 0.82, 0.24, 0.95, 0.18),
            section(1.85, 0.82, 0.24, 0.92, 0.18),
            section(2.15, 0.76, 0.28, 0.8, 0.2),
        ],
        body,
        gloss=0.5,
        edge=0.86,
    )
    _el_solid(
        p,
        f,
        [
            section(-1.45, 0.74, 0.92, 0.96, 0.05),
            section(-1.05, 0.7, 0.92, 1.45, 0.14),
            section(0.35, 0.7, 0.92, 1.45, 0.14),
            section(0.8, 0.74, 0.92, 0.96, 0.05),
        ],
        (60, 74, 92),
        gloss=0.6,
        edge=None,
    )
    _el_solid(
        p,
        f,
        [section(-1.06, 0.68, 1.38, 1.47, 0.08), section(0.36, 0.68, 1.38, 1.47, 0.08)],
        roof,
        gloss=0.4,
        edge=0.86,
    )
    shown = 1.0 if math.cos(heading) - math.sin(heading) > 0 else -1.0
    for a in (-0.35,):
        _el_rod(p, f, at(a, 0.72 * shown, 0.95), at(a, 0.7 * shown, 1.42), 0.07, roof)
    grille = [at(2.16, -0.4, 0.42), at(2.16, 0.4, 0.42), at(2.16, 0.4, 0.66), at(2.16, -0.4, 0.66)]
    if _air_dot((math.cos(heading), -math.sin(heading), 0.0), _air_eye()) > 0:
        p.polygon([f.at(*q) for q in grille], EL_CHROME)
        for side in (-0.58, 0.58):
            x, y = f.at(*at(2.17, side, 0.62))
            p.blob(x - 0.12 * M, y - 0.12 * M, x + 0.12 * M, y + 0.12 * M, (240, 236, 214))
    _el_wheels(p, f, at, (-1.35, 1.3), 0.74, 0.33, heading, True)


def _el_lorry(
    p: Painter, f: Frame, u: float, v: float, heading: float, cab: RGB, body: RGB
) -> None:
    """A lorry of the fifties: a rounded cab behind a long bonnet and mudguards, and a tall box
    body for the sets, on four wheels."""
    at = _el_car_frame(u, v, 0.0, heading)

    def section(a: float, hw: float, low: float, high: float, r: float) -> list[P3]:
        return [
            at(a, -hw, low),
            at(a, hw, low),
            at(a, hw, high - r),
            at(a, hw - r, high),
            at(a, -hw + r, high),
            at(a, -hw, high - r),
        ]

    _el_wheels(p, f, at, (-2.0, 2.6), 0.95, 0.48, heading, False)
    _el_solid(
        p,
        f,
        [section(-3.4, 0.5, 0.45, 0.85, 0.0), section(3.4, 0.5, 0.45, 0.85, 0.0)],
        (40, 40, 44),
        edge=None,
    )
    _el_solid(
        p,
        f,
        [section(-3.6, 1.18, 0.95, 3.5, 0.08), section(1.0, 1.18, 0.95, 3.5, 0.08)],
        body,
        gloss=0.1,
        edge=0.82,
    )
    _el_solid(
        p,
        f,
        [
            section(1.15, 1.05, 0.8, 2.75, 0.3),
            section(2.25, 1.05, 0.8, 2.75, 0.3),
            section(2.6, 1.0, 0.8, 1.75, 0.25),
        ],
        cab,
        gloss=0.4,
        edge=0.84,
    )
    _el_solid(
        p,
        f,
        [section(2.5, 0.62, 0.75, 1.72, 0.25), section(3.65, 0.55, 0.75, 1.5, 0.3)],
        cab,
        gloss=0.45,
        edge=0.84,
    )
    for a0, a1 in ((2.2, 3.6),):
        _el_solid(
            p,
            f,
            [section(a0, 1.08, 0.75, 1.15, 0.3), section(a1, 1.0, 0.75, 1.05, 0.3)],
            shade(cab, 0.8),
            gloss=0.3,
            edge=0.84,
        )
    shown = 1.0 if math.cos(heading) - math.sin(heading) > 0 else -1.0
    w = 1.06 * shown
    win = [at(1.45, w, 1.85), at(2.1, w, 1.85), at(2.1, w, 2.5), at(1.45, w, 2.5)]
    p.polygon([f.at(*q) for q in win], EL_CAB_GLASS)
    screen = [
        at(2.27, -0.85, 1.9),
        at(2.27, 0.85, 1.9),
        at(2.27, 0.85, 2.55),
        at(2.27, -0.85, 2.55),
    ]
    if _air_dot((math.cos(heading), -math.sin(heading), 0.0), _air_eye()) > 0:
        p.polygon([f.at(*q) for q in screen], EL_CAB_GLASS)
        grille = [
            at(3.66, -0.4, 0.85),
            at(3.66, 0.4, 0.85),
            at(3.66, 0.4, 1.4),
            at(3.66, -0.4, 1.4),
        ]
        p.polygon([f.at(*q) for q in grille], EL_CHROME)
    stripe = [
        at(-3.55, 1.19 * shown, 1.4),
        at(0.95, 1.19 * shown, 1.4),
        at(0.95, 1.19 * shown, 1.62),
        at(-3.55, 1.19 * shown, 1.62),
    ]
    p.polygon([f.at(*q) for q in stripe], shade(body, 0.8))
    _el_wheels(p, f, at, (-2.0, 2.6), 1.0, 0.48, heading, True)


def _el_person(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    coat: RGB,
    legs: RGB = (52, 56, 70),
    carrying: bool = False,
    z: float = 0.0,
) -> None:
    """Someone 1.75 m tall standing at (u, v), `z` up, carrying a carton if `carrying`."""
    x, y = f.at(u, v, z)
    p.soft([(x - 0.25 * M, y - 0.12 * M, x + 0.6 * M, y + 0.16 * M)], EL_SHADOW, 0.4, 0.08)
    _bar(p, (x - 0.1 * M, y), (x - 0.1 * M, y - 0.85 * M), 0.17 * M, shade(legs, 0.85))
    _bar(p, (x + 0.1 * M, y), (x + 0.1 * M, y - 0.85 * M), 0.17 * M, shade(legs, 0.7))
    body = [(-0.25, 0.8), (0.25, 0.8), (0.22, 1.45), (-0.22, 1.45)]
    p.polygon([(x + a * M, y - b * M) for a, b in body], coat)
    dark = [(0.06, 0.8), (0.25, 0.8), (0.22, 1.45), (0.06, 1.45)]
    p.polygon([(x + a * M, y - b * M) for a, b in dark], shade(coat, 0.78))
    p.blob(x - 0.13 * M, y - 1.74 * M, x + 0.13 * M, y - 1.44 * M, EL_SKIN)
    p.blob(x - 0.13 * M, y - 1.78 * M, x + 0.13 * M, y - 1.62 * M, (70, 52, 40))
    if carrying:
        _el_carton(p, f, u - 0.3, v - 0.55, z + 0.95, (0.55, 0.45, 0.45), True)


def _el_tree(
    p: Painter, f: Frame, u: float, v: float, high: float, rng: random.Random, k: int = 0
) -> None:
    """A leafy tree `high` metres tall at (u, v), its crown of tufted clumps lit from the left."""
    dark, mid, light = LEAVES[k % len(LEAVES)]
    x, y = f.at(u, v)
    r = high * 0.28 * M
    p.soft([(x - r * 0.6, y - r * 0.3, x + r * 1.5, y + r * 0.4)], EL_SHADOW, 0.35, 0.3)
    _bar(p, (x, y), (x, y - high * 0.45 * M), 0.22 * M, TRUNK)
    cy = y - high * 0.62 * M
    p.blob(x - r, cy - r * 1.05, x + r, cy + r * 0.95, dark)
    for _ in range(5):
        dx, dy = rng.uniform(-0.55, 0.35) * r, rng.uniform(-0.7, 0.2) * r
        s = rng.uniform(0.45, 0.62) * r
        p.blob(x + dx - s, cy + dy - s, x + dx + s, cy + dy + s * 0.9, mid)
    for _ in range(3):
        dx, dy = rng.uniform(-0.6, 0.0) * r, rng.uniform(-0.85, -0.3) * r
        s = rng.uniform(0.25, 0.38) * r
        p.blob(x + dx - s, cy + dy - s, x + dx + s, cy + dy + s * 0.8, light)


def _el_bed(
    p: Painter, f: Frame, u0: float, u1: float, v0: float, v1: float, rng: random.Random
) -> None:
    """A bed of roses edged in soil along a front: low shrubs dotted with flowers."""
    a = f.at
    p.polygon([a(u0, v0), a(u1, v0), a(u1, v1), a(u0, v1)], (92, 74, 54))
    u = u0 + 0.4
    while u < u1 - 0.2:
        x, y = a(u, (v0 + v1) / 2)
        s = 0.42 * M
        p.blob(x - s, y - s * 1.3, x + s, y + s * 0.4, (54, 96, 50))
        p.blob(x - s * 0.6, y - s * 1.3, x + s * 0.3, y - s * 0.5, (76, 120, 62))
        if rng.random() < 0.8:
            fx, fy = x + rng.uniform(-0.2, 0.2) * M, y - rng.uniform(0.3, 0.7) * M
            p.blob(fx - 0.1 * M, fy - 0.1 * M, fx + 0.1 * M, fy + 0.1 * M, EL_ROSE)
        u += 0.8


def _el_bays(p: Painter, f: Frame, u0: float, u1: float, v0: float, v1: float, step: float) -> None:
    """White lines marking out parking bays across the asphalt from `u0` to `u1`."""
    u = u0
    while u <= u1 + 0.01:
        _el_rod(p, f, (u, v0, 0.0), (u, v1, 0.0), 0.1, (226, 226, 220))
        u += step


# The small plant -------------------------------------------------------------------------------


def electronics_plant() -> Sprite:
    """A radio and television factory of the fifties: a block of two storeys, 22 by 10 m, its
    long front framed in concrete with ribbon windows over white spandrels and its ends of pale
    brick, a glazed stair tower showing its flights rising over the flat roof beside the
    entrance under a thin canopy, and on the roof a slim lattice test mast carrying an H aerial,
    a yagi and a dipole; behind it a north-light assembly hall of pale brick under a sawtooth
    roof, a loading dock at its end where a lorry takes on cartons of television and radio sets,
    cable drums of copper wire and drums of chemicals by the goods door, and staff cars of the
    day parked on the asphalt beside the block."""
    rng = random.Random(1956)
    p, f = _el_frame(60, 64, (30, 42), (11.2, 6.3))
    lay_ground(
        p,
        f,
        [(-8.8, -2.0), (-0.2, -2.0), (-0.2, 3.4), (-8.8, 3.4)],
        "asphalt",
        kerb=True,
        seed=31,
    )
    lay_ground(
        p,
        f,
        [(11.6, -0.3), (20.0, -0.3), (20.0, -2.4), (11.6, -2.4)],
        "concrete",
        kerb=True,
        seed=32,
    )
    lay_ground(
        p,
        f,
        [(22.0, 4.0), (30.0, 4.0), (31.6, 6.0), (31.6, 15.0), (29.6, 16.4), (22.0, 16.4)],
        "asphalt",
        kerb=True,
        seed=33,
    )
    _el_bays(p, f, -8.6, -0.2, -1.8, 3.0, 2.8)
    _el_tree(p, f, -8.0, 5.0, 7.0, rng, 1)
    for k, cu in enumerate((-7.2, -4.4, -1.6)):
        _el_car(p, f, cu, 0.6, -math.pi / 2, EL_CAR_PAINTS[k])
    block = (0.0, 22.0, 0.0, 10.0)
    hall = (4.0, 22.0, 10.0, 16.4)
    _el_cast(p, f, block, 8.5, 0.3)
    _el_cast(p, f, hall, 6.5, 0.3)
    _el_sawtooth(p, f, hall, 5.0, 4, 2.2, rng)

    def roof(z: float) -> None:
        _el_box(p, f, (1.6, 4.4), (6.8, 9.2), (z, z + 2.4), EL_RENDER, shade(EL_FELT, 1.1))
        _el_mast(p, f, 3.6, 4.2, z, 12.5, 1.2, 0.5, banded=2)
        for uu in (11.0, 14.5):
            _el_box(
                p, f, (uu, uu + 2.0), (6.2, 8.2), (z, z + 1.0), (176, 180, 184), (196, 200, 204)
            )
            _el_turned(
                p,
                f,
                uu + 1.0,
                7.2,
                z + 1.0,
                [(0.0, 0.55), (0.35, 0.55)],
                (120, 124, 128),
                (60, 62, 66),
            )

    floors = (0.0, 4.0)
    _el_block(p, f, block, floors, 8.4, 5, rng, roof)
    front = Face(f, 12.0, 0.0, True)
    _el_entrance(p, front, 1.7, 2.0)
    _el_canopy(p, front, 0.2, 3.4, 3.2, 2.2)
    _el_stair_tower(p, f, (15.4, 18.8, -2.2, 0.0), floors, 10.6)
    end_hall = Face(f, hall[1], hall[2], False)
    _el_high_windows(p, end_hall, 0.6, 5.8, 2.8, 4.3)
    _el_shutter(p, end_hall, 3.2, 3.2, 2.9, 1.2)
    _el_dock(p, f, end_hall, 0.6, 5.8, 2.2)
    _el_drum(p, f, 23.4, 7.6, 0.75, (0.0, 1.0))
    _el_drum(p, f, 25.2, 7.8, 0.75, (1.0, 0.0))
    for k, (bu, bv) in enumerate(((27.0, 6.6), (27.8, 6.8), (28.6, 6.4))):
        _el_barrel(p, f, bu, bv, (EL_CHEMICAL, (208, 186, 70), EL_CHEMICAL)[k])
    _el_pallet(p, f, 22.5, 14.2, 1.2, 2, False, rng)
    _el_pallet(p, f, 22.5, 10.8, 1.2, 3, True, rng)
    _el_person(p, f, 23.6, 12.6, EL_OVERALLS, carrying=True, z=1.2)
    _el_lorry(p, f, 28.3, 13.2, 0.0, (40, 70, 58), (226, 222, 206))
    _el_bed(p, f, 0.3, 11.6, -0.25, -1.15, rng)
    _el_person(p, f, 20.2, -1.6, EL_SUIT)
    _el_person(p, f, 14.2, -1.8, EL_LAB_COAT)
    return p.sprite()


# The big plant ---------------------------------------------------------------------------------

EL_CURTAIN_GLASS: RGB = (62, 92, 106)
EL_SPANDREL: RGB = (150, 168, 176)
EL_ALUMINIUM: RGB = (206, 212, 216)
EL_FORKLIFT: RGB = (214, 164, 44)


def _el_curtain(
    p: Painter,
    face: Face,
    long: float,
    z0: float,
    z1: float,
    storey: float,
    pane: float = 1.25,
    glass: RGB = EL_CURTAIN_GLASS,
    spandrel: RGB = EL_SPANDREL,
) -> None:
    """A curtain wall of glass from `z0` up to `z1` along a wall: a band of enamelled spandrel
    panels at every floor, `storey` apart, the glass between catching the sky, and slim
    aluminium mullions every `pane` metres."""
    _pane(p, face, 0, long, z0, z1, glass)
    a = face.at
    z = z0
    while z < z1 - 0.3:
        top = min(z1, z + storey)
        _pane(p, face, 0, long, z, z + 0.9, spandrel)
        s = 0.0
        while s < long - 0.1:
            t = min(long, s + pane)
            p.polygon(
                [
                    a(s + 0.05, top - 0.05),
                    a(s + (t - s) * 0.8, top - 0.05),
                    a(s + 0.05, z + 0.9 + (top - z - 0.9) * 0.3),
                ],
                face.tone(shade(glass, 1.3)),
            )
            s = t
        _rod(p, face, (0, z + 0.9), (long, z + 0.9), 0.06, EL_ALUMINIUM)
        _rod(p, face, (0, z), (long, z), 0.08, EL_ALUMINIUM)
        z += storey
    s = 0.0
    while s <= long + 0.01:
        _rod(p, face, (s, z0), (s, z1), 0.08, EL_ALUMINIUM)
        s += pane


def _el_research(
    p: Painter,
    f: Frame,
    ground: tuple[float, float, float, float],
    floors: int,
    rng: random.Random,
    on_roof: Callable[[float], None] | None = None,
) -> tuple[Face, Face]:
    """A research block of the fifties on stilts: `floors` storeys clad in a curtain wall of
    glass and enamel over an open ground floor of slim concrete columns round a glazed lobby set
    back, its end of pale brick, under a flat roof with a thin projecting slab."""
    u0, u1, v0, v1 = ground
    storey, lift = 3.4, 3.6
    top = lift + floors * storey + 0.4
    lobby = (u0 + 1.4, u1 - 1.4, v0 + 1.6, v1 - 1.2)
    lit_lobby, side_lobby = _hall(p, f, lobby, 0, lift, EL_RENDER)
    _pane(p, lit_lobby, 0, lobby[1] - lobby[0], 0, lift, (60, 72, 84))
    for s in range(1, int(lobby[1] - lobby[0]) + 1, 2):
        _rod(p, lit_lobby, (s, 0), (s, lift), 0.07, EL_ALUMINIUM)
    _pane(p, side_lobby, 0, lobby[3] - lobby[2], 0, lift, EL_BRICK)
    _el_roof_far(p, f, ground, top, rng)
    if on_roof is not None:
        on_roof(top - 0.5)
    lit, end = _hall(p, f, ground, lift, top, EL_RENDER)
    _el_curtain(p, lit, u1 - u0, lift, top - 0.5, storey)
    _pane(p, end, 0, v1 - v0, lift, top, EL_BRICK)
    _brickwork(p, Wall(end, v1 - v0, top), lift + 0.3, top - 0.5, EL_BRICK, rng)
    _pane(p, lit, 0, u1 - u0, top - 0.5, top, EL_CONCRETE)
    _pane(p, end, 0, v1 - v0, top - 0.5, top, EL_CONCRETE)
    _pane(p, lit, 0, u1 - u0, lift - 0.45, lift + 0.05, EL_CONCRETE)
    _pane(p, end, 0, v1 - v0, lift - 0.45, lift + 0.05, EL_CONCRETE)
    _el_roof_near(p, f, ground, top)
    step = (u1 - u0) / 4
    for k in range(5):
        cu = u0 + min(max(k * step, 0.3), u1 - u0 - 0.3)
        _el_box(
            p,
            f,
            (cu - 0.25, cu + 0.25),
            (v0 + 0.2, v0 + 0.7),
            (0, lift - 0.45),
            EL_CONCRETE,
            None,
            0.85,
        )
    for vv in (v0 + (v1 - v0) * 0.5, v1 - 0.6):
        _el_box(
            p,
            f,
            (u1 - 0.7, u1 - 0.2),
            (vv - 0.25, vv + 0.25),
            (0, lift - 0.45),
            EL_CONCRETE,
            None,
            0.85,
        )
    return lit, end


def _el_forklift(
    p: Painter, f: Frame, u: float, v: float, heading: float, rng: random.Random
) -> None:
    """A fork-lift truck of the sixties in mustard paint under its overhead guard, a pallet of
    cartons raised on its forks."""
    at = _el_car_frame(u, v, 0.0, heading)
    _el_wheels(p, f, at, (-0.6, 0.5), 0.5, 0.28, heading, False)
    body = [
        [at(a, -0.5, 0.2), at(a, 0.5, 0.2), at(a, 0.5, 1.0), at(a, -0.5, 1.0)]
        for a in (-0.95, 0.75)
    ]
    _el_solid(p, f, body, EL_FORKLIFT, 0.3)
    seat = [
        [at(a, -0.25, 1.0), at(a, 0.25, 1.0), at(a, 0.25, 1.35), at(a, -0.25, 1.35)]
        for a in (-0.5, -0.15)
    ]
    _el_solid(p, f, seat, (50, 50, 54), 0.1)
    for a, w in ((-0.85, -0.45), (-0.85, 0.45), (0.55, -0.45), (0.55, 0.45)):
        _el_rod(p, f, at(a, w, 1.0), at(a, w, 2.1), 0.06, (50, 50, 54))
    roof = [at(-0.85, -0.45, 2.1), at(0.55, -0.45, 2.1), at(0.55, 0.45, 2.1), at(-0.85, 0.45, 2.1)]
    p.polygon([f.at(*q) for q in roof], (70, 70, 74))
    for w in (-0.3, 0.3):
        _el_rod(p, f, at(0.85, w, 0.1), at(0.85, w, 2.2), 0.1, (64, 64, 68))
    lift = 0.9
    _el_box(
        p,
        f,
        *_el_span(at, (0.95, 2.15), (-0.55, 0.55)),
        (lift, lift + 0.14),
        EL_PALLET,
        shade(EL_PALLET, 1.08),
        0.7,
    )
    for du in (1.0, 1.58):
        for dw in (-0.5, 0.02):
            uu, vv, _ = at(du, dw, 0)
            _el_carton(p, f, min(uu, uu + 0.0), vv - 0.48, lift + 0.14, (0.56, 0.48, 0.5), True)
    _el_wheels(p, f, at, (-0.6, 0.5), 0.52, 0.28, heading, True)


def _el_span(
    at: Local, a: tuple[float, float], w: tuple[float, float]
) -> tuple[tuple[float, float], ...]:
    """The u and v ranges a box `a` along and `w` across a heading of a quarter turn or none
    covers on the ground."""
    corners = [at(x, y, 0) for x in a for y in w]
    us, vs = [c[0] for c in corners], [c[1] for c in corners]
    return (min(us), max(us)), (min(vs), max(vs))


def big_electronics_plant() -> Sprite:
    """A radio and television works of the fifties: a factory block of three storeys, 28 by
    11 m, framed in concrete with ribbon windows over white spandrels and ends of pale brick, a
    glazed stair tower rising over its roof beside the entrance canopy; a research block on
    stilts in a curtain wall of glass and grey enamel, set back on the lawn, with the works' tall
    lattice test mast on its roof, its top in red and white bands, carrying a dish, an H aerial
    and a yagi; behind, a north-light assembly hall of five teeth, its loading dock busy with a
    lorry, a fork-lift and pallets of cartons of television and radio sets, cable drums of
    copper wire and drums of chemicals; and a car park of staff cars of the day."""
    rng = random.Random(1959)
    p, f = _el_frame(80, 90, (40, 58), (14.0, 9.0))
    lay_ground(
        p, f, [(0.4, -1.4), (14.2, -1.4), (14.2, -6.8), (0.4, -6.8)], "asphalt", kerb=True, seed=41
    )
    lay_ground(
        p,
        f,
        [(14.2, -0.3), (22.6, -0.3), (22.6, -4.6), (14.2, -4.6)],
        "concrete",
        kerb=True,
        seed=42,
    )
    lay_ground(
        p,
        f,
        [(-7.6, -1.0), (-4.4, -1.0), (-4.4, -4.2), (0.4, -4.2), (0.4, -5.4), (-7.6, -5.4)],
        "concrete",
        kerb=True,
        seed=43,
    )
    lay_ground(
        p,
        f,
        [(26.0, 11.6), (35.4, 13.0), (35.4, 20.6), (31.0, 24.6), (26.0, 24.8)],
        "asphalt",
        kerb=True,
        seed=44,
    )
    _el_bays(p, f, 0.6, 14.0, -1.8, -6.3, 2.7)
    block = (0.0, 26.0, 0.0, 11.0)
    hall = (3.0, 26.0, 11.0, 25.0)
    research = (-11.0, -1.0, -1.0, 8.6)
    _el_cast(p, f, block, 11.6, 0.3)
    _el_cast(p, f, hall, 7.5, 0.3)
    _el_sawtooth(p, f, hall, 5.5, 5, 2.4, rng)

    def research_roof(z: float) -> None:
        _el_box(p, f, (-4.4, -1.8), (5.0, 7.6), (z, z + 2.6), EL_RENDER, shade(EL_FELT, 1.1))
        _el_mast(p, f, -7.4, 4.4, z, 17.0, 1.6, 0.7, banded=3, dish=True)

    _el_research(p, f, research, 2, rng, research_roof)

    def roof(z: float) -> None:
        for uu in (5.0, 9.0, 13.0):
            _el_box(
                p, f, (uu, uu + 2.2), (6.6, 8.8), (z, z + 1.1), (176, 180, 184), (196, 200, 204)
            )
            _el_turned(
                p,
                f,
                uu + 1.1,
                7.7,
                z + 1.1,
                [(0.0, 0.6), (0.4, 0.6)],
                (120, 124, 128),
                (60, 62, 66),
            )
        _el_box(p, f, (20.0, 23.6), (6.0, 9.4), (z, z + 2.6), EL_RENDER, shade(EL_FELT, 1.1))

    floors = (0.0, 3.8, 7.6)
    _el_block(p, f, block, floors, 11.6, 6, rng, roof)
    front = Face(f, 14.0, 0.0, True)
    _el_entrance(p, front, 2.4, 2.4)
    _el_canopy(p, front, 0.4, 4.4, 3.3, 3.0)
    _el_stair_tower(p, f, (18.4, 21.8, -2.2, 0.0), floors, 14.2)
    end_hall = Face(f, hall[1], hall[2], False)
    _el_high_windows(p, end_hall, 0.8, 13.2, 3.0, 4.8)
    _el_shutter(p, end_hall, 5.0, 3.2, 2.9, 1.2)
    _el_shutter(p, end_hall, 10.0, 3.2, 2.9, 1.2)
    _el_dock(p, f, end_hall, 1.6, 12.4, 2.2)
    _el_drum(p, f, 27.2, 24.3, 0.8, (0.0, 1.0))
    _el_drum(p, f, 29.2, 23.2, 0.8, (1.0, 0.0))
    _el_drum(p, f, 31.0, 22.0, 0.7, (1.0, 0.0))
    for k, (bu, bv) in enumerate(((33.0, 19.8), (33.8, 20.0), (34.6, 19.6), (33.4, 19.0))):
        _el_barrel(p, f, bu, bv, (EL_CHEMICAL, (208, 186, 70), EL_CHEMICAL, EL_CHEMICAL)[k])
    _el_pallet(p, f, 26.5, 21.0, 1.2, 2, False, rng)
    _el_pallet(p, f, 26.5, 18.4, 1.2, 3, True, rng)
    _el_pallet(p, f, 26.5, 12.8, 1.2, 3, True, rng)
    _el_person(p, f, 27.6, 14.0, EL_OVERALLS, carrying=True, z=1.2)
    _el_forklift(p, f, 30.6, 18.8, 0.0, rng)
    _el_lorry(p, f, 32.2, 15.6, 0.0, (40, 70, 58), (226, 222, 206))
    for k, (tu, tv) in enumerate(((-12.8, 4.2), (-5.6, -7.0))):
        _el_tree(p, f, tu, tv, 7.5 - k * 0.6, rng, k)
    _el_bed(p, f, 0.4, 14.2, -0.25, -1.15, rng)
    for k, cu in enumerate((1.9, 4.6, 10.0, 12.7)):
        _el_car(p, f, cu, -4.0, -math.pi / 2, EL_CAR_PAINTS[(k + 3) % len(EL_CAR_PAINTS)])
    _el_person(p, f, 20.6, -3.4, EL_SUIT)
    _el_person(p, f, -6.0, -2.4, EL_LAB_COAT)
    _el_person(p, f, -2.4, -4.8, EL_LAB_COAT)
    _el_person(p, f, 16.8, -2.8, (150, 60, 60), (60, 56, 70))
    return p.sprite()


# The mega plant --------------------------------------------------------------------------------

EL_FIN: RGB = (226, 226, 220)
EL_LOUVRE: RGB = (150, 154, 156)


def _el_tower(
    p: Painter,
    f: Frame,
    ground: tuple[float, float, float, float],
    lift: float,
    floors: int,
    rng: random.Random,
    on_roof: Callable[[float], None],
) -> tuple[Face, Face, float]:
    """A slab of offices of the sixties: `floors` storeys clad on its long lit face in a curtain
    wall of glass and grey enamel between slim white fins, its end of pale brick with a slot of
    stair windows, raised over a glazed lobby set back behind its columns. Returns its lit wall,
    its end and the height of its roof felt."""
    u0, u1, v0, v1 = ground
    storey = 3.4
    top = lift + floors * storey + 0.6
    long, deep = u1 - u0, v1 - v0
    lobby = (u0 + 1.2, u1 - 1.2, v0 + 1.6, v1 - 1.2)
    lit_lobby, side_lobby = _hall(p, f, lobby, 0, lift, EL_RENDER)
    _pane(p, lit_lobby, 0, lobby[1] - lobby[0], 0, lift, (58, 70, 82))
    for k in range(int(lobby[1] - lobby[0])):
        _rod(p, lit_lobby, (k + 0.5, 0), (k + 0.5, lift), 0.07, EL_ALUMINIUM)
    _rod(p, lit_lobby, (0, 3.0), (lobby[1] - lobby[0], 3.0), 0.07, EL_ALUMINIUM)
    for k in range(3):
        s = 3.0 + k * 4.2
        _pane(p, lit_lobby, s, s + 0.5, 0, 2.6, (226, 214, 160))
    _pane(p, side_lobby, 0, lobby[3] - lobby[2], 0, lift, EL_BRICK)
    _el_roof_far(p, f, ground, top, rng)
    on_roof(top - 0.5)
    lit, end = _hall(p, f, ground, lift, top, EL_RENDER)
    _el_curtain(p, lit, long, lift, top - 0.6, storey, 1.3)
    k = 0.0
    while k <= long + 0.01:
        _pane(p, lit, max(0.0, k - 0.14), min(long, k + 0.14), lift, top - 0.6, EL_FIN, o=0.25)
        k += 2.6
    _pane(p, lit, 0, long, top - 0.6, top, EL_CONCRETE)
    _pane(p, end, 0, deep, lift, top, EL_BRICK)
    _brickwork(p, Wall(end, deep, top), lift + 0.2, top - 0.6, EL_BRICK, rng)
    _pane(p, end, deep / 2 - 0.7, deep / 2 + 0.7, lift + 0.6, top - 1.2, EL_GLASS)
    z = lift + 0.6
    while z < top - 1.2:
        _rod(p, end, (deep / 2 - 0.7, z), (deep / 2 + 0.7, z), 0.1, EL_CONCRETE)
        z += storey
    _rod(p, end, (deep / 2, lift + 0.6), (deep / 2, top - 1.2), 0.06, EL_MULLION)
    _pane(p, end, 0, deep, top - 0.6, top, EL_CONCRETE)
    for face, length in ((lit, long), (end, deep)):
        _pane(p, face, 0, length, lift - 0.6, lift + 0.05, EL_CONCRETE)
    _el_roof_near(p, f, ground, top)
    for kk in range(6):
        cu = u0 + 0.6 + (long - 1.2) * kk / 5
        _el_box(
            p,
            f,
            (cu - 0.3, cu + 0.3),
            (v0 + 0.2, v0 + 0.8),
            (0, lift - 0.6),
            EL_CONCRETE,
            None,
            0.85,
        )
    for vv in (v0 + deep * 0.5, v1 - 0.7):
        _el_box(
            p,
            f,
            (u1 - 0.8, u1 - 0.2),
            (vv - 0.3, vv + 0.3),
            (0, lift - 0.6),
            EL_CONCRETE,
            None,
            0.85,
        )
    return lit, end, top - 0.5


def _el_penthouse(
    p: Painter, f: Frame, ground: tuple[float, float, float, float], z0: float, high: float
) -> None:
    """A plant room on a tower's roof, of white render banded with louvres for its fans."""
    u0, u1, v0, v1 = ground
    lit, end = _hall(p, f, ground, z0, z0 + high, EL_RENDER, shade(EL_FELT, 1.12))
    for face, long in ((lit, u1 - u0), (end, v1 - v0)):
        for zz in (z0 + 1.0, z0 + 2.1):
            _pane(p, face, 0.6, long - 0.6, zz, zz + 0.8, EL_LOUVRE)
            for t in (0.2, 0.45, 0.7):
                _rod(p, face, (0.6, zz + t), (long - 0.6, zz + t), 0.05, shade(EL_LOUVRE, 0.7))
        _ledge(p, face, -0.1, long + 0.1, z0 + high, 0.18, 0.22, EL_COPING)


def _el_pool(p: Painter, f: Frame, u0: float, u1: float, v0: float, v1: float) -> None:
    """A shallow reflecting pool in a coping of white concrete, the sky lying in its water."""
    a = f.at
    rim = 0.45
    p.polygon([a(u0, v0, 0.25), a(u1, v0, 0.25), a(u1, v1, 0.25), a(u0, v1, 0.25)], EL_COPING)
    p.polygon([a(u0, v0, 0.25), a(u1, v0, 0.25), a(u1, v0, 0), a(u0, v0, 0)], shade(EL_COPING, 0.9))
    p.polygon(
        [a(u1, v0, 0.25), a(u1, v1, 0.25), a(u1, v1, 0), a(u1, v0, 0)], shade(EL_COPING, 0.74)
    )
    inner = [(u0 + rim, v0 + rim), (u1 - rim, v0 + rim), (u1 - rim, v1 - rim), (u0 + rim, v1 - rim)]
    p.polygon([a(u, v, 0.1) for u, v in inner], EL_WATER)
    p.polygon(
        [
            a(u0 + rim, v1 - rim, 0.1),
            a(u1 - rim, v1 - rim, 0.1),
            a(u1 - rim - 1.5, v1 - rim - 1.2, 0.1),
            a(u0 + rim, v1 - rim - 1.2, 0.1),
        ],
        shade(EL_WATER, 0.86),
    )
    rng = random.Random(7)
    for _ in range(int((u1 - u0) * (v1 - v0) / 4)):
        u = rng.uniform(u0 + rim + 0.5, u1 - rim - 1.5)
        v = rng.uniform(v0 + rim + 0.3, v1 - rim - 0.3)
        _el_rod(p, f, (u, v, 0.1), (u + rng.uniform(0.6, 1.4), v, 0.1), 0.06, shade(EL_WATER, 1.35))
    for u, v in ((u0 + (u1 - u0) * 0.3, (v0 + v1) / 2), (u0 + (u1 - u0) * 0.7, (v0 + v1) / 2)):
        x, y = a(u, v, 0.1)
        p.soft([(x - 0.5 * M, y - 2.6 * M, x + 0.5 * M, y)], (236, 242, 246), 0.7, 0.15)
        p.soft([(x - 0.8 * M, y - 0.3 * M, x + 0.8 * M, y + 0.3 * M)], (220, 232, 240), 0.6, 0.1)


def _el_birch(p: Painter, f: Frame, u: float, v: float, high: float, rng: random.Random) -> None:
    """A slender silver birch, its white trunk under a light, open crown."""
    x, y = f.at(u, v)
    p.soft([(x - 0.4 * M, y - 0.2 * M, x + 1.6 * M, y + 0.4 * M)], EL_SHADOW, 0.3, 0.2)
    _bar(p, (x, y), (x, y - high * 0.7 * M), 0.18 * M, (230, 228, 220))
    for k in range(4):
        yy = y - high * (0.12 + 0.13 * k) * M
        _bar(p, (x - 0.09 * M, yy), (x + 0.09 * M, yy), 0.06 * M, (60, 56, 52))
    dark, mid, light = LEAVES[2]
    cy = y - high * 0.68 * M
    r = high * 0.18 * M
    p.blob(x - r, cy - r * 1.5, x + r, cy + r * 1.2, dark)
    for _ in range(5):
        dx, dy = rng.uniform(-0.6, 0.4) * r, rng.uniform(-1.2, 0.6) * r
        s = rng.uniform(0.35, 0.5) * r
        p.blob(x + dx - s, cy + dy - s, x + dx + s, cy + dy + s, mid)
    for _ in range(3):
        dx, dy = rng.uniform(-0.7, 0.0) * r, rng.uniform(-1.3, -0.2) * r
        s = rng.uniform(0.2, 0.3) * r
        p.blob(x + dx - s, cy + dy - s, x + dx + s, cy + dy + s, light)


# The whole cell's hexagon in painter units round its middle: its half width and its half height.
EL_HEX_HALF = 32.6
EL_HEX_TOP = EL_HEX_HALF * 0.577
EL_SAUCER: RGB = (234, 232, 224)


def _el_hexagon(inset: float) -> list[tuple[float, float]]:
    """The corners of the cell's hexagon on the screen, in painter units round the anchor,
    `inset` metres in from its edges: back, right top, right bottom, front, left bottom and left
    top."""
    half, top = EL_HEX_HALF - inset * M * 1.15, EL_HEX_TOP - inset * M * 0.66
    return [
        (0, -top),
        (half, -top / 2),
        (half, top / 2),
        (0, top),
        (-half, top / 2),
        (-half, -top / 2),
    ]


def _el_lay(
    p: Painter,
    f: Frame,
    corners: Sequence[tuple[float, float]],
    surface: str,
    seed: int,
    kerb: bool = True,
) -> None:
    """Lays `surface` over the ground inside `corners` (u, v), kept a little inside the cell."""
    outline = _clip([f.at(u, v) for u, v in corners], _el_hexagon(2.5))
    if len(outline) >= 3:
        lay(p, outline, surface, kerb=kerb, seed=seed)


def _el_saucer(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """A round lecture hall of the sixties: a saucer of white concrete ringed by a band of glass,
    held up on splayed legs over a glazed drum of a foyer, a little lantern on its crown."""
    _el_turned(p, f, u, v, 0, [(0.0, 3.0), (3.7, 3.0)], (60, 72, 84), (60, 72, 84), 20, 0.5)
    for k in range(10):
        t = 2 * math.pi * k / 10 + 0.2
        if math.cos(t) - math.sin(t) < -0.2:
            continue
        a = (u + 3.02 * math.cos(t), v + 3.02 * math.sin(t), 0.0)
        b = (u + 3.02 * math.cos(t), v + 3.02 * math.sin(t), 3.6)
        _el_rod(p, f, a, b, 0.07, EL_ALUMINIUM)
    for k in range(8):
        t = 2 * math.pi * k / 8 + 0.4
        foot = (u + 4.2 * math.cos(t), v + 4.2 * math.sin(t), 0.0)
        for dt in (-0.22, 0.22):
            head = (u + 5.6 * math.cos(t + dt), v + 5.6 * math.sin(t + dt), 4.4)
            _el_rod(p, f, foot, head, 0.32, shade(EL_SAUCER, 0.9))
    profile = [
        (3.8, 3.4),
        (4.6, 5.6),
        (5.5, 6.9),
        (6.3, 7.3),
        (7.1, 7.2),
        (8.2, 6.2),
        (9.4, 4.2),
        (10.1, 2.2),
    ]
    _el_turned(p, f, u, v, 0, profile, EL_SAUCER, shade(EL_SAUCER, 1.04), 32, 0.15)
    _el_turned(p, f, u, v, 5.85, [(0.0, 7.36), (0.75, 7.36)], (64, 80, 98), None, 32, 0.6, True)
    for k in range(32):
        t = 2 * math.pi * k / 32
        if math.cos(t) - math.sin(t) < 0.1:
            continue
        a = (u + 7.38 * math.cos(t), v + 7.38 * math.sin(t), 5.85)
        b = (u + 7.38 * math.cos(t), v + 7.38 * math.sin(t), 6.6)
        _el_rod(p, f, a, b, 0.06, EL_ALUMINIUM)
    for k in range(16):
        t = 2 * math.pi * k / 16
        if math.cos(t) - math.sin(t) < -0.6:
            continue
        rim = [(u + r * math.cos(t), v + r * math.sin(t), z) for z, r in profile[4:]]
        _el_rod(p, f, rim[0], rim[-1], 0.05, shade(EL_SAUCER, 0.9))
    _el_turned(p, f, u, v, 10.0, [(0.0, 1.0), (0.9, 1.0)], (88, 104, 120), EL_SAUCER, 16, 0.5)
    _el_turned(p, f, u, v, 10.9, [(0.0, 1.2), (0.25, 1.2)], EL_SAUCER, EL_SAUCER, 16, 0.2)


def mega_electronics_plant() -> Sprite:
    """A great electronics campus of the sixties filling its whole cell: a slab of offices of
    thirteen storeys, 24 by 11 m, its long front a curtain wall of glass and grey enamel between
    white fins, its ends of pale brick, over a glazed lobby on columns, its plant room crowned by
    the works' lattice test mast with its dish, H aerial and yagi and its head in red and white;
    a long laboratory wing of four storeys across the site and a second of three, framed in
    concrete with ribbon windows, round a court of lawn left to the grass with a reflecting pool
    and its fountains, silver birches and paths; a round lecture hall of white concrete like a
    saucer on splayed legs; a north-light assembly hall behind, its dock busy with a lorry and
    pallets of cartons of television and radio sets, cable drums of copper wire and drums of
    chemicals; and a car park full of the cars of the day."""
    rng = random.Random(1963)
    p, f = _el_frame(74, 100, (37, 74), (0.0, 0.0))
    window = _el_hexagon(2.5)
    tower = (-22.0, 2.0, 10.0, 21.0)
    lab = (-10.0, 20.0, -2.0, 8.0)
    wing = (-28.0, -18.0, -10.0, 6.0)
    hall = (3.0, 16.0, 10.0, 22.0)
    saucer = (-10.0, -13.0)
    _el_lay(p, f, [(12.0, -6.6), (24.4, -6.6), (24.4, -17.6), (12.0, -17.6)], "asphalt", 51)
    _el_lay(p, f, [(16.4, -17.6), (19.6, -17.6), (19.6, -30.0), (16.4, -30.0)], "asphalt", 52)
    _el_lay(p, f, [(-10.0, -2.0), (20.0, -2.0), (20.0, -6.6), (-10.0, -6.6)], "concrete", 53)
    _el_lay(p, f, [(-3.4, -15.2), (12.0, -15.2), (12.0, -17.4), (-3.4, -17.4)], "concrete", 55)
    ring = [
        (saucer[0] + 8.6 * math.cos(t), saucer[1] + 8.6 * math.sin(t))
        for t in (2 * math.pi * k / 32 for k in range(32))
    ]
    _el_lay(p, f, ring, "concrete", 56)
    _el_lay(p, f, [(-18.0, -2.0), (-10.0, -2.0), (-10.0, -4.4), (-18.0, -4.4)], "concrete", 57)
    _el_lay(
        p, f, [(16.0, 9.6), (26.6, 9.6), (26.6, 14.6), (21.4, 20.6), (16.0, 22.6)], "asphalt", 58
    )
    _el_bays(p, f, 12.4, 23.2, -6.9, -11.0, 2.7)
    _el_bays(p, f, 12.4, 23.2, -13.2, -17.3, 2.7)
    _el_cast(p, f, tower, 34.0, 0.3, window)
    _el_cast(p, f, wing, 11.6, 0.3, window)
    _el_cast(p, f, hall, 7.7, 0.3, window)
    _el_cast(p, f, lab, 15.4, 0.3, window)

    def tower_roof(z: float) -> None:
        _el_penthouse(p, f, (-17.0, -4.0, 12.6, 18.4), z, 3.6)
        _el_mast(p, f, -7.6, 15.6, z + 3.6, 19.0, 1.9, 0.8, banded=3, dish=True)
        _el_box(p, f, (-2.4, -0.2), (13.0, 15.2), (z, z + 1.1), (176, 180, 184), (196, 200, 204))

    _el_tower(p, f, tower, 5.0, 13, rng, tower_roof)
    _el_sawtooth(p, f, hall, 5.5, 4, 2.2, rng)
    end_hall = Face(f, hall[1], hall[2], False)
    _el_high_windows(p, end_hall, 0.8, 11.2, 3.0, 4.8)
    _el_shutter(p, end_hall, 2.8, 3.0, 2.9, 1.2)
    _el_shutter(p, end_hall, 7.4, 3.0, 2.9, 1.2)
    _el_dock(p, f, end_hall, 0.6, 10.6, 2.2)
    _el_drum(p, f, 20.6, 18.9, 0.7, (1.0, 0.0))
    for k, (bu, bv) in enumerate(((19.2, 17.4), (20.0, 17.0), (19.4, 16.4))):
        _el_barrel(p, f, bu, bv, (EL_CHEMICAL, (208, 186, 70), EL_CHEMICAL)[k])
    _el_pallet(p, f, 16.5, 17.8, 1.2, 3, True, rng)
    _el_pallet(p, f, 16.5, 15.6, 1.2, 2, False, rng)
    _el_person(p, f, 17.4, 14.4, EL_OVERALLS, carrying=True, z=1.2)
    _el_lorry(p, f, 22.0, 12.4, 0.0, (40, 70, 58), (226, 222, 206))

    def roof_of(ground: tuple[float, float, float, float]) -> Callable[[float], None]:
        u0, u1, v0, v1 = ground

        def roof(z: float) -> None:
            mid_u, mid_v = (u0 + u1) / 2, (v0 + v1) / 2
            spots = (
                [(u0 + (u1 - u0) * t, mid_v) for t in (0.2, 0.4, 0.6, 0.8)]
                if u1 - u0 > v1 - v0
                else [(mid_u, v0 + (v1 - v0) * t) for t in (0.3, 0.6, 0.85)]
            )
            for su, sv in spots:
                _el_box(
                    p,
                    f,
                    (su - 1.1, su + 1.1),
                    (sv - 1.1, sv + 1.1),
                    (z, z + 1.1),
                    (176, 180, 184),
                    (196, 200, 204),
                )
                _el_turned(
                    p, f, su, sv, z + 1.1, [(0.0, 0.6), (0.4, 0.6)], (120, 124, 128), (60, 62, 66)
                )

        return roof

    _el_block(p, f, wing, (0.0, 3.8, 7.6), 11.6, 4, rng, roof_of(wing), along=False)
    _el_entrance(p, Face(f, wing[1], wing[2], False), 9.4, 1.8)
    lab_lit, _ = _el_block(p, f, lab, (0.0, 3.8, 7.6, 11.4), 15.4, 7, rng, roof_of(lab))
    _el_entrance(p, lab_lit, 12.9, 2.4)
    _el_canopy(p, lab_lit, 10.6, 15.2, 3.3, 3.2)
    _el_person(p, f, -16.0, -3.4, EL_LAB_COAT)
    _el_saucer(p, f, *saucer, rng)
    _el_pool(p, f, 0.4, 10.0, -13.4, -8.4)
    for k, (tu, tv) in enumerate(((0.0, -14.4), (3.4, -14.6), (6.8, -14.4), (10.2, -14.2))):
        _el_birch(p, f, tu, tv, 9.0 - (k % 2) * 0.8, rng)
    _el_person(p, f, -2.6, -6.0, EL_LAB_COAT)
    _el_person(p, f, -1.2, -16.2, EL_SUIT)
    _el_person(p, f, 6.0, -4.2, EL_LAB_COAT)
    _el_person(p, f, 10.6, -3.8, (150, 60, 60), (60, 56, 70))
    _el_person(p, f, -3.4, -19.6, EL_SUIT)
    paints = EL_CAR_PAINTS
    for k, cu in enumerate((13.75, 16.45, 21.85)):
        _el_car(p, f, cu, -9.0, -math.pi / 2, paints[k % len(paints)])
    for k, cu in enumerate((13.75, 19.15, 21.85)):
        _el_car(p, f, cu, -15.2, math.pi / 2, paints[(k + 4) % len(paints)])
    _el_car(p, f, 18.0, -22.0, -math.pi / 2, paints[8])
    for k, (tu, tv) in enumerate(
        ((-17.0, -20.0), (-5.0, -27.0), (8.0, -25.0), (26.0, -4.0), (-26.0, -9.0))
    ):
        _el_tree(p, f, tu, tv, 8.0 - (k % 3) * 0.6, rng, k)
    return p.sprite()
