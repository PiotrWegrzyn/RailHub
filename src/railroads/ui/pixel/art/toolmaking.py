"""Tool works, small, big and mega: Sheffield edge-tool works of the 1850s modelled in metres like
the homes (parts.METRE), in soot-darkened brick under blue slates. The small one is a two-storey
forge and finishing shop with its hearth glowing through an open door, a grinding hull beside it
with spare grindstones leant on its wall, a rack of new spades and scythes by the door and a cart
of steel bars come in; the big one is a works round a courtyard with the row of short square
stacks of its crucible melting shop; the mega one a great steel and tool works behind a grand
office front of sandstone, with a long melting shop of many crucible stacks and a tilt-hammer
shed thundering at its side."""

import math
import random
from collections.abc import Callable
from itertools import pairwise

import numpy as np

from railroads.ui.pixel.art.arms_and_rails import (
    _arched,
    _block,
    _cylinder,
    _face,
    _flat_on,
    _on_face,
    _rod3,
    _seen_through,
    _straight,
)
from railroads.ui.pixel.art.grounds import lay_ground
from railroads.ui.pixel.art.homes import (
    SHADED,
    Face,
    Frame,
    Slope,
    Wall,
    _band,
    _brickwork,
    _caps,
    _gutter,
    _hall,
    _ledge,
    _pane,
    _rod,
    _roof_plane,
    _shadow,
    _strip,
)
from railroads.ui.pixel.art.luxury_houses import _lux_horse, _lux_wheel
from railroads.ui.pixel.art.painter import RGB, Painter, Point, Sprite, shade
from railroads.ui.pixel.art.parts import METRE, _bar

M = METRE

TOOL_BRICK: RGB = (108, 64, 54)
TOOL_SOOT: RGB = (34, 28, 28)
TOOL_STONE: RGB = (190, 176, 146)
TOOL_SLATE: RGB = (70, 76, 90)
TOOL_PAINT: RGB = (72, 86, 100)
TOOL_GLASS: RGB = (48, 56, 68)
TOOL_GLOW: RGB = (244, 124, 38)
TOOL_HOT: RGB = (255, 218, 130)
TOOL_STEEL: RGB = (204, 210, 218)
TOOL_BAR: RGB = (88, 94, 106)
TOOL_ASH: RGB = (222, 196, 144)
TOOL_LEATHER: RGB = (120, 74, 44)
TOOL_GRIT: RGB = (206, 192, 158)
TOOL_IRON: RGB = (42, 42, 46)
TOOL_COKE: RGB = (62, 60, 60)
TOOL_SMOKE: RGB = (150, 146, 148)
TOOL_TIMBER: RGB = (112, 86, 62)
TOOL_GLOOM: RGB = (24, 20, 20)
TOOL_SKIN: RGB = (226, 180, 146)
TOOL_SHIRT: RGB = (226, 222, 208)
TOOL_CLOTH: RGB = (58, 56, 60)
TOOL_WATER: RGB = (64, 84, 96)


# The canvas ----------------------------------------------------------------------------------
def _tool_canvas(u: float, v: float, wide: float, up: float, down: float) -> tuple[Painter, Frame]:
    """A painter with its anchor on the ground at (u, v) metres, room `wide` painter units either
    side of it, `up` above and `down` below, and the frame that puts (u, v) on the anchor."""
    p = Painter(2 * wide, up + down, (wide, up))
    return p, Frame(-(u + v) * M, -(u - v) * M / 2)


def _tool_done(p: Painter) -> Sprite:
    """The sprite cut down to what is drawn on it, its anchor kept where it was."""
    box = p.image.getchannel("A").getbbox()
    if box is None:
        return p.sprite()
    x0, y0, _, _ = box
    ax, ay = p.anchor
    return Sprite(p.image.crop(box), (ax - x0, ay - y0))


# Walls and roofs -----------------------------------------------------------------------------
def _tool_soot(
    p: Painter, face: Face, s0: float, s1: float, z0: float, z1: float, k: float
) -> None:
    """Soot laid `k` deep over a wall from `s0` to `s1` along it, fading in from `z0` to dark at
    `z1`: what the smoke of the works leaves on its brick."""
    steps = 5
    for i in range(steps):
        a = z0 + (z1 - z0) * i / steps
        _shadow(p, face, s0, s1, a, z1, k / steps)


def _tool_streak(
    p: Painter, face: Face, s: float, z0: float, z1: float, wide: float, k: float
) -> None:
    """A streak of soot washed down a wall from `z1` to `z0` at `s` along it, narrowing as it runs."""
    a = face.at
    p.glaze(
        [a(s - wide / 2, z1), a(s + wide / 2, z1), a(s + wide / 6, z0), a(s - wide / 6, z0)],
        TOOL_SOOT,
        k,
    )


def _tool_walls(
    p: Painter,
    f: Frame,
    rng: random.Random,
    ground: tuple[float, float, float, float],
    eaves: float,
    wall: RGB = TOOL_BRICK,
    plinth: float = 0.5,
) -> tuple[Face, Face]:
    """A block of soot-darkened brick on `ground` up to `eaves`: brick courses over a darker
    plinth, sootier towards the top. Its lit and shaded walls."""
    u0, u1, v0, v1 = ground
    lit, side = _hall(p, f, ground, 0, eaves, wall)
    for face, long in ((lit, u1 - u0), (side, v1 - v0)):
        _brickwork(p, Wall(face, long, eaves), plinth, eaves, wall, rng)
        _pane(p, face, 0, long, 0, plinth, shade(wall, 0.7))
        _ledge(p, face, 0, long, plinth, 0.05, 0.08, shade(wall, 0.8))
        _tool_soot(p, face, 0, long, eaves * 0.3, eaves, 0.45)
    return lit, side


def _tool_roof_u(
    p: Painter,
    f: Frame,
    rng: random.Random,
    ground: tuple[float, float, float, float],
    eaves: float,
    rise: float,
    wall: RGB = TOOL_BRICK,
    roof: RGB = TOOL_SLATE,
    gable: Callable[[Face], None] | None = None,
    eave: float = 0.35,
    verge: float = 0.3,
) -> Slope:
    """A slate roof whose ridge runs along the lit wall, its brick gable on the shaded end with
    whatever `gable` puts on it, a gutter along its eave. Its front plane."""
    u0, u1, v0, v1 = ground
    deep, long = v1 - v0, u1 - u0
    k = rise / (deep / 2)
    ze = eaves - eave * k
    run, reach = long + 2 * verge, deep / 2 + eave
    top = ((0.0, reach), (run, reach))
    front = Slope((u0 - verge, v0 - eave, ze), (1, 0), (0, 1), k, run, top)
    back = Slope((u1 + verge, v1 + eave, ze), (-1, 0), (0, -1), k, run, top)
    lit = Face(f, u0, v0, True)
    _shadow(p, lit, 0, long, eaves - 0.45, eaves, 0.3)
    end = Face(f, u1, v0, False)
    _roof_plane(p, f, back, shade(roof, 0.62), "slate", rng)
    apex = eaves + rise
    p.polygon(
        [end.at(0, eaves - 0.05), end.at(deep, eaves - 0.05), end.at(deep / 2, apex)],
        end.tone(wall),
    )
    _brickwork(p, Wall(end, deep, eaves, apex), eaves, apex, wall, rng)
    _tool_soot(p, Face(f, u1, v0, False), deep * 0.2, deep * 0.8, eaves, apex, 0.2)
    if gable is not None:
        gable(end)
    a = end.at
    p.glaze(
        [
            a(0, eaves),
            a(deep / 2, apex),
            a(deep, eaves),
            a(deep - 0.5, eaves),
            a(deep / 2, apex - 0.6),
            a(0.5, eaves),
        ],
        (20, 18, 30),
        0.24,
    )
    _strip(p, f, back, 0, verge, shade(roof, 0.62))
    _roof_plane(p, f, front, roof, "slate", rng)
    _caps(p, f, front, roof)
    board = shade(roof, 0.5)
    _band(
        p,
        f,
        [
            (u1 + verge, v0 - eave, ze),
            (u1 + verge, (v0 + v1) / 2, apex),
            (u1 + verge, v1 + eave, ze),
        ],
        0.22,
        shade(board, SHADED),
    )
    _gutter(p, f, front, board, 1)
    return front


def _tool_roof_v(
    p: Painter,
    f: Frame,
    rng: random.Random,
    ground: tuple[float, float, float, float],
    eaves: float,
    rise: float,
    wall: RGB = TOOL_BRICK,
    roof: RGB = TOOL_SLATE,
    gable: Callable[[Face], None] | None = None,
    eave: float = 0.35,
    verge: float = 0.3,
) -> tuple[Slope, Slope]:
    """A slate roof whose ridge runs back from the lit wall, so the lit wall rises into a brick
    gable with whatever `gable` puts on it, a gutter along its shaded eave. Its left and right
    planes."""
    u0, u1, v0, v1 = ground
    wide, deep = u1 - u0, v1 - v0
    k = rise / (wide / 2)
    ze = eaves - eave * k
    run, reach = deep + 2 * verge, wide / 2 + eave
    top = ((0.0, reach), (run, reach))
    right = Slope((u1 + eave, v0 - verge, ze), (0, 1), (-1, 0), k, run, top)
    left = Slope((u0 - eave, v1 + verge, ze), (0, -1), (1, 0), k, run, top)
    face = Face(f, u0, v0, True)
    side = Face(f, u1, v0, False)
    _shadow(p, side, 0, deep, eaves - 0.45, eaves, 0.3)
    apex = eaves + rise
    _roof_plane(p, f, left, shade(roof, 0.86), "slate", rng)
    p.polygon(
        [face.at(0, eaves - 0.05), face.at(wide, eaves - 0.05), face.at(wide / 2, apex)],
        face.tone(wall),
    )
    _brickwork(p, Wall(face, wide, eaves, apex), eaves, apex, wall, rng)
    _tool_soot(p, face, wide * 0.2, wide * 0.8, eaves, apex, 0.2)
    if gable is not None:
        gable(face)
    a = face.at
    p.glaze(
        [
            a(0, eaves),
            a(wide / 2, apex),
            a(wide, eaves),
            a(wide - 0.5, eaves),
            a(wide / 2, apex - 0.6),
            a(0.5, eaves),
        ],
        (20, 18, 30),
        0.24,
    )
    _strip(p, f, left, run - verge, run, shade(roof, 0.86))
    _roof_plane(p, f, right, shade(roof, SHADED), "slate", rng)
    _caps(p, f, right, shade(roof, SHADED))
    board = shade(roof, 0.5)
    mid = (u0 + u1) / 2
    _band(
        p,
        f,
        [(u0 - eave, v0 - verge, ze), (mid, v0 - verge, apex), (u1 + eave, v0 - verge, ze)],
        0.22,
        board,
    )
    _gutter(p, f, right, board, SHADED)
    return left, right


def _tool_rooflights(
    p: Painter, f: Frame, slope: Slope, spots: list[float], wide: float, b0: float, b1: float
) -> None:
    """Glazed lights let into a plane of roof `wide` across at each of `spots` along its eave, from
    `b0` to `b1` in from it: iron frames, three panes the sky shines in, and the slates round them."""
    for a in spots:
        frame = [
            (a - 0.06, b0 - 0.06),
            (a + wide + 0.06, b0 - 0.06),
            (a + wide + 0.06, b1 + 0.06),
            (a - 0.06, b1 + 0.06),
        ]
        p.polygon([f.spot(slope.spot(*c)) for c in frame], TOOL_IRON)
        glass = [
            (a + 0.05, b0 + 0.04),
            (a + wide - 0.05, b0 + 0.04),
            (a + wide - 0.05, b1 - 0.04),
            (a + 0.05, b1 - 0.04),
        ]
        p.polygon([f.spot(slope.spot(*c)) for c in glass], (108, 132, 148))
        sheen = [
            (a + 0.05, b1 - 0.04),
            (a + wide * 0.55, b1 - 0.04),
            (a + 0.05, b0 + (b1 - b0) * 0.35),
        ]
        p.polygon([f.spot(slope.spot(*c)) for c in sheen], (156, 178, 192))
        for k in (1, 2):
            x = a + wide * k / 3
            _bar(p, f.spot(slope.spot(x, b0)), f.spot(slope.spot(x, b1)), 0.05 * M, TOOL_IRON)


def _tool_louvre(
    p: Painter, f: Frame, u0: float, u1: float, vm: float, ridge: float, wide: float = 1.3
) -> None:
    """A louvred vent astride a ridge running along u from `u0` to `u1` over (vm, ridge), letting the
    smoke and heat of the hearths out between its slats under a little slate roof of its own."""
    h = wide / 2
    for (va, za), (vb, zb) in pairwise([(vm - h, ridge - 0.3), (vm - h, ridge + 0.7)]):
        _face(p, f, [(u0, va, za), (u1, va, za), (u1, vb, zb), (u0, vb, zb)], (52, 50, 52), 0.7)
    _face(
        p,
        f,
        [
            (u1, vm - h, ridge - 0.3),
            (u1, vm + h, ridge - 0.3),
            (u1, vm + h, ridge + 0.7),
            (u1, vm - h, ridge + 0.7),
        ],
        (52, 50, 52),
        0.7,
    )
    lit = Face(f, u0, vm - h, True)
    for z in np.arange(ridge - 0.1, ridge + 0.65, 0.16):
        _rod(p, lit, (0.05, z), (u1 - u0 - 0.05, z), 0.06, (98, 94, 92))
    side = Face(f, u1, vm - h, False)
    for z in np.arange(ridge - 0.1, ridge + 0.65, 0.16):
        _rod(p, side, (0.05, z), (wide - 0.05, z), 0.06, (80, 76, 74))
    e = 0.2
    cap = [(vm - h - e, ridge + 0.6), (vm, ridge + 1.15), (vm + h + e, ridge + 0.6)]
    _face(
        p,
        f,
        [
            (u0 - e, cap[0][0], cap[0][1]),
            (u1 + e, cap[0][0], cap[0][1]),
            (u1 + e, cap[1][0], cap[1][1]),
            (u0 - e, cap[1][0], cap[1][1]),
        ],
        TOOL_SLATE,
        0.7,
    )
    _face(
        p,
        f,
        [
            (u1 + e, cap[0][0], cap[0][1]),
            (u1 + e, cap[1][0], cap[1][1]),
            (u1 + e, cap[2][0], cap[2][1]),
        ],
        shade(TOOL_SLATE, 0.8),
        0.7,
    )


def _tool_taking_in(
    p: Painter, face: Face, s: float, z0: float, z1: float, wide: float = 1.2
) -> None:
    """A taking-in door on an upper floor with a stone sill, and the timber hoist beam over it
    jutting out under the eaves with its chain hanging."""
    _pane(p, face, s - wide / 2 - 0.08, s + wide / 2 + 0.08, z0, z1 + 0.1, shade(TOOL_BRICK, 0.5))
    _pane(p, face, s - wide / 2, s + wide / 2, z0, z1, TOOL_PAINT)
    for k in range(1, 4):
        x = s - wide / 2 + wide * k / 4
        _rod(p, face, (x, z0 + 0.05), (x, z1 - 0.05), 0.03, shade(TOOL_PAINT, 0.72))
    _ledge(p, face, s - wide / 2 - 0.15, s + wide / 2 + 0.15, z0 + 0.05, 0.16, 0.14, TOOL_STONE)
    _bar(p, face.at(s, z1 + 0.45), face.at(s, z1 + 0.45, 1.0), 0.18 * M, face.tone(TOOL_TIMBER))
    _bar(p, face.at(s, z1 + 0.35, 0.9), face.at(s, z0 + 0.6, 0.9), 0.04 * M, (58, 54, 50))
    x, y = face.at(s, z0 + 0.55, 0.9)
    p.blob(x - 0.08 * M, y - 0.08 * M, x + 0.08 * M, y + 0.08 * M, (58, 54, 50))


# Openings ------------------------------------------------------------------------------------
def _tool_window(
    p: Painter,
    face: Face,
    s: float,
    z0: float,
    z1: float,
    wide: float,
    cols: int = 3,
    rows: int = 4,
    glow: float = 0.0,
    wall: RGB = TOOL_BRICK,
) -> None:
    """A small-paned iron window `wide` across about `s`, from its sill `z0` up to `z1`, under a
    segmental arch of brick headers on a stone sill; the forge lighting its lower panes `glow` of
    the way up."""
    s0, s1 = s - wide / 2, s + wide / 2
    rise = wide * 0.12
    _flat_on(
        p, face, _arched(s0 - 0.12, s1 + 0.12, z1 - rise, z1 - rise, rise + 0.26), shade(wall, 0.84)
    )
    _flat_on(p, face, _arched(s0, s1, z0, z1 - rise, rise), shade(wall, 0.45))
    g0, g1 = (s0 + 0.08, s1) if face.lit else (s0, s1 - 0.08)
    glass = _arched(g0, g1, z0 + 0.05, z1 - rise, rise * 0.9)
    _flat_on(p, face, glass, TOOL_GLASS)
    if glow > 0:
        _pane(p, face, g0, g1, z0 + 0.05, z0 + (z1 - z0) * glow, shade(TOOL_GLOW, 0.62))
        _pane(p, face, g0, g1, z0 + 0.05, z0 + (z1 - z0) * glow * 0.45, shade(TOOL_GLOW, 0.86))
    a = face.at
    p.polygon(
        [
            a(g0, z1 - rise),
            a(g0 + (g1 - g0) * 0.55, z1 - rise),
            a(g0, z1 - rise - (z1 - z0) * 0.45),
        ],
        face.tone(shade(TOOL_GLASS, 1.7)),
    )
    for i in range(1, cols):
        x = g0 + (g1 - g0) * i / cols
        _rod(p, face, (x, z0 + 0.05), (x, z1 - rise + rise * 0.6), 0.05, TOOL_PAINT)
    for j in range(1, rows):
        z = z0 + 0.05 + (z1 - rise - z0 - 0.05) * j / rows
        _rod(p, face, (g0, z), (g1, z), 0.05, TOOL_PAINT)
    _ledge(p, face, s0 - 0.1, s1 + 0.1, z0 + 0.02, 0.12, 0.1, TOOL_STONE)


def _tool_long_window(
    p: Painter,
    face: Face,
    s0: float,
    s1: float,
    z0: float,
    z1: float,
    lights: int,
    wall: RGB = TOOL_BRICK,
) -> None:
    """The long workshop window of a top floor where the little mesters sit at their benches by the
    light: one band of small panes from `s0` to `s1` divided by timber mullions into `lights`, under
    a stone lintel on a stone sill."""
    _pane(p, face, s0, s1, z0, z1, shade(wall, 0.45))
    g0, g1 = (s0 + 0.08, s1) if face.lit else (s0, s1 - 0.08)
    _pane(p, face, g0, g1, z0 + 0.05, z1 - 0.02, TOOL_GLASS)
    a = face.at
    step = (g1 - g0) / lights
    for i in range(lights):
        x0 = g0 + step * i
        p.polygon(
            [a(x0, z1 - 0.02), a(x0 + step * 0.6, z1 - 0.02), a(x0, z1 - (z1 - z0) * 0.55)],
            face.tone(shade(TOOL_GLASS, 1.55 + 0.25 * ((i * 7) % 3 == 0))),
        )
    for i in range(1, lights):
        x = g0 + step * i
        _rod(p, face, (x, z0), (x, z1), 0.13, shade(TOOL_PAINT, 0.9))
    for i in range(lights):
        for frac in (1 / 3, 2 / 3):
            x = g0 + step * (i + frac)
            _rod(p, face, (x, z0 + 0.05), (x, z1 - 0.02), 0.035, TOOL_PAINT)
        for j in (1, 2):
            z = z0 + (z1 - z0) * j / 3
            _rod(p, face, (g0 + step * i, z), (g0 + step * (i + 1), z), 0.035, TOOL_PAINT)
    _pane(p, face, s0 - 0.15, s1 + 0.15, z1, z1 + 0.28, TOOL_STONE, k=0.92)
    _ledge(p, face, s0 - 0.15, s1 + 0.15, z0 + 0.02, 0.14, 0.12, TOOL_STONE)


def _tool_doorway(
    p: Painter,
    f: Frame,
    face: Face,
    s: float,
    wide: float,
    tall: float,
    inside: Callable[[], None],
    leaf: int = -1,
    wall: RGB = TOOL_BRICK,
) -> None:
    """A wide doorway under a segmental arch of brick headers, `wide` across about `s` and `tall`,
    open on what `inside` draws in the gloom of the shop behind, its planked door swung back flat
    against the wall to the left (`leaf` -1), the right (1) or nowhere (0)."""
    s0, s1 = s - wide / 2, s + wide / 2
    rise = wide * 0.14
    _flat_on(
        p,
        face,
        _arched(s0 - 0.22, s1 + 0.22, tall - rise, tall - rise, rise + 0.34),
        shade(wall, 0.82),
    )
    opening = _arched(s0, s1, 0, tall - rise, rise)
    _flat_on(p, face, opening, TOOL_GLOOM)
    with _seen_through(p, _on_face(face, opening)):
        inside()
    jamb = (s0, s0 + 0.12) if face.lit else (s1 - 0.12, s1)
    _pane(p, face, *jamb, 0, tall - rise, shade(wall, 0.55))
    if leaf:
        a0, a1 = (
            (s0 - wide / 2 - 0.05, s0 - 0.05) if leaf < 0 else (s1 + 0.05, s1 + wide / 2 + 0.05)
        )
        _pane(p, face, a0, a1, 0.02, tall - rise - 0.1, TOOL_PAINT, o=0.08)
        planks = 6
        for i in range(1, planks):
            x = a0 + (a1 - a0) * i / planks
            _rod(p, face, (x, 0.05), (x, tall - rise - 0.15), 0.03, shade(TOOL_PAINT, 0.7), 0.08)
        for z in (0.5, tall - rise - 0.6):
            _rod(p, face, (a0 + 0.05, z), (a1 - 0.05, z), 0.1, shade(TOOL_PAINT, 0.82), 0.09)
        _rod(
            p,
            face,
            (a0 + 0.05, 0.5),
            (a1 - 0.05, tall - rise - 0.6),
            0.08,
            shade(TOOL_PAINT, 0.82),
            0.09,
        )


def _tool_deep(face: Face, s: float, z: float, d: float) -> Point:
    """The point on the screen `d` metres in behind a wall that shows through it at `s` along the
    wall and `z` up it: what lies behind an opening shows that much higher and further along."""
    return face.at(s - d if face.lit else s + d, z - d, -d)


def _tool_floor(
    p: Painter, face: Face, s0: float, s1: float, colour: RGB, deep: float = 5.0
) -> None:
    """The floor behind an opening from `s0` to `s1` along a wall, `deep` back into the shop."""
    a = face.at
    p.polygon(
        [
            a(s0 - deep - 1, 0, 0),
            a(s1 + deep + 1, 0, 0),
            a(s1 + deep + 1, 0, -deep),
            a(s0 - deep - 1, 0, -deep),
        ],
        colour,
    )


def _tool_hearth(p: Painter, face: Face, s0: float, s1: float, tall: float) -> Callable[[], None]:
    """What shows through a smithy's doorway from `s0` to `s1` along a wall, `tall` high: its
    floor of trodden earth lit orange, the brick hearth with the fire white-hot on it just in
    from the door, the glow filling the gloom and the anvil black against it."""

    def inside() -> None:
        q = _tool_deep
        _tool_floor(p, face, s0, s1, (70, 40, 28))
        hs = s0 + (s1 - s0) * 0.32
        fx, fy = q(face, hs, 0.95, 1.5)
        r = 1.6 * M
        p.soft(
            [(fx - r * 1.4, fy - r, fx + r * 1.4, fy + r * 1.2)], shade(TOOL_GLOW, 0.62), 0.9, 0.8
        )
        p.soft([(fx - r * 0.7, fy - r * 0.5, fx + r * 0.7, fy + r * 0.6)], TOOL_GLOW, 0.85, 0.35)
        d0, d1 = 1.5, 2.3
        body = [
            q(face, hs - 0.6, 0, d0),
            q(face, hs + 0.6, 0, d0),
            q(face, hs + 0.6, 0.8, d0),
            q(face, hs - 0.6, 0.8, d0),
        ]
        p.polygon(body, (92, 50, 38))
        top = [
            q(face, hs - 0.6, 0.8, d0),
            q(face, hs + 0.6, 0.8, d0),
            q(face, hs + 0.6, 0.8, d1),
            q(face, hs - 0.6, 0.8, d1),
        ]
        p.polygon(top, (118, 62, 40))
        fire = [
            q(face, hs - 0.35, 0.8, d0 + 0.15),
            q(face, hs + 0.35, 0.8, d0 + 0.15),
            q(face, hs + 0.25, 0.8, d1 - 0.2),
            q(face, hs - 0.25, 0.8, d1 - 0.2),
        ]
        p.polygon(fire, TOOL_HOT)
        p.blob(*_tool_box(q(face, hs, 0.85, d0 + 0.35), 0.22, 0.1), (255, 252, 226))
        a_s = s0 + (s1 - s0) * 0.72
        d = 0.8
        p.polygon(
            [
                q(face, a_s - 0.1, 0, d),
                q(face, a_s + 0.1, 0, d),
                q(face, a_s + 0.1, 0.5, d),
                q(face, a_s - 0.1, 0.5, d),
            ],
            TOOL_GLOOM,
        )
        p.polygon(
            [
                q(face, a_s - 0.38, 0.5, d),
                q(face, a_s + 0.3, 0.5, d),
                q(face, a_s + 0.24, 0.72, d),
                q(face, a_s - 0.3, 0.72, d),
            ],
            TOOL_GLOOM,
        )
        p.polygon(
            [
                q(face, a_s - 0.38, 0.72, d),
                q(face, a_s + 0.24, 0.72, d),
                q(face, a_s + 0.24, 0.72, d + 0.25),
                q(face, a_s - 0.38, 0.72, d + 0.25),
            ],
            (120, 70, 46),
        )

    return inside


def _tool_spill(p: Painter, face: Face, s0: float, s1: float, reach: float) -> None:
    """The glow of a forge spilling out of its doorway from `s0` to `s1` over the ground before it."""
    a, b = face.at(s0 + 0.2, 0, reach * 0.5), face.at(s1 - 0.2, 0, reach * 0.5)
    x, y = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    w = abs(b[0] - a[0]) / 2 + reach * 0.4 * M
    h = reach * 0.45 * M
    p.soft([(x - w, y - h, x + w, y + h)], TOOL_GLOW, 0.32, 0.5)


def _tool_box(at: Point, rx: float, ry: float) -> tuple[float, float, float, float]:
    """The box round an ellipse `rx` by `ry` metres about `at` on the screen."""
    x, y = at
    return x - rx * M, y - ry * M, x + rx * M, y + ry * M


# Stacks and smoke ------------------------------------------------------------------------------
def _tool_smoke(
    p: Painter, f: Frame, u: float, v: float, z: float, size: float, puffs: int = 3
) -> None:
    """Soft smoke rising from (u, v, z), drifting a little to the right as it climbs and thins."""
    x, y = f.at(u, v, z)
    blobs = [
        (x + (dx - r) * M, y + (dy - r) * M, x + (dx + r) * M, y + (dy + r) * M)
        for dx, dy, r in ((0.15, -0.5, size), (0.7, -1.6, size * 1.35), (1.5, -2.9, size * 1.7))[
            :puffs
        ]
    ]
    p.soft(blobs, TOOL_SMOKE, 0.6, 0.3)


def _tool_forge_stack(
    p: Painter, f: Frame, u: float, v: float, side: float, z0: float, z1: float
) -> None:
    """A square brick forge stack `side` a side standing on (u, v) from `z0` up to `z1`, a band of
    corbelled brick and a stone cap at its top, black with soot over its top courses."""
    h = side / 2
    at = _straight(0, 0)
    _block(p, f, at, (u - h, u + h), (-v - h, -v + h), (z0, z1 - 0.5), TOOL_BRICK, None, 0.75)
    lit, side_face = Face(f, u - h, v - h, True), Face(f, u + h, v - h, False)
    for face in (lit, side_face):
        z = z1 - 0.8
        while z > z0 + 0.2:
            _rod(p, face, (0, z), (side, z), 0.03, shade(TOOL_BRICK, 0.7))
            z -= 0.3
        _shadow(p, face, 0, side, z1 - 2.2, z1 - 0.5, 0.35)
    _block(
        p,
        f,
        at,
        (u - h - 0.1, u + h + 0.1),
        (-v - h - 0.1, -v + h + 0.1),
        (z1 - 0.5, z1 - 0.2),
        shade(TOOL_BRICK, 0.7),
        None,
        0.75,
    )
    _block(
        p,
        f,
        at,
        (u - h - 0.14, u + h + 0.14),
        (-v - h - 0.14, -v + h + 0.14),
        (z1 - 0.2, z1),
        shade(TOOL_STONE, 0.7),
        shade(TOOL_STONE, 0.5),
        0.75,
    )
    x, y = f.at(u, v, z1)
    p.blob(*_tool_box((x, y), h * 0.8, h * 0.4), TOOL_GLOOM)


def _tool_iron_flue(
    p: Painter, f: Frame, u: float, v: float, z0: float, z1: float, r: float = 0.28
) -> None:
    """A slim iron flue from a steam boiler standing on (u, v) from `z0` to `z1`, banded where its
    plates are riveted, a flared cap on top."""
    _cylinder(p, f, (u, v, z0), (u, v, z1), r, TOOL_IRON, steps=12, gloss=0.12)
    for z in np.arange(z0 + 1.2, z1 - 0.3, 1.4):
        _cylinder(p, f, (u, v, z), (u, v, z + 0.12), r + 0.04, shade(TOOL_IRON, 1.3), steps=12)
    _cylinder(
        p,
        f,
        (u, v, z1),
        (u, v, z1 + 0.25),
        r + 0.04,
        shade(TOOL_IRON, 1.2),
        r1=r + 0.2,
        cap=TOOL_GLOOM,
        steps=12,
    )


# Grinding ---------------------------------------------------------------------------------------
def _tool_grindstone(
    p: Painter,
    f: Frame,
    centre: tuple[float, float, float],
    axis: tuple[float, float, float],
    r: float,
    thick: float,
) -> None:
    """A round grindstone of pale sandstone `r` round and `thick` through, its middle at `centre`
    and its axle hole along `axis`, its face worn smooth and its rim a little darker."""
    u, v, z = centre
    au, av, az = axis
    a = (u - au * thick / 2, v - av * thick / 2, z - az * thick / 2)
    b = (u + au * thick / 2, v + av * thick / 2, z + az * thick / 2)
    _cylinder(p, f, a, b, r, shade(TOOL_GRIT, 0.92), cap=TOOL_GRIT, steps=20)
    near = b if (au - av + az) > 0 else a
    x, y = f.at(*near)
    q = r * 0.16
    p.blob(*_tool_box((x, y), q, q * (0.5 if az == 0 else 1)), (90, 80, 66))


def _tool_leant_stones(p: Painter, f: Frame, face: Face, s: float, count: int) -> None:
    """Spare grindstones leant against a wall one behind another from `s` along it, the biggest
    nearest the wall."""
    for k in range(count):
        r = 0.85 - 0.12 * k
        out = 0.25 + 0.36 * k
        u, v = face.ground(s + 0.15 * k, out)
        axis = (0.0, -1.0, 0.0) if face.lit else (1.0, 0.0, 0.0)
        _tool_grindstone(p, f, (u, v, r), axis, r, 0.26)


def _tool_stone_pile(p: Painter, f: Frame, u: float, v: float, count: int) -> None:
    """New grindstones from the quarry laid flat one on another at (u, v), each a little smaller."""
    for k in range(count):
        _tool_grindstone(p, f, (u, v, 0.14 + 0.28 * k), (0.0, 0.0, 1.0), 0.9 - 0.06 * k, 0.26)


def _tool_sparks(
    p: Painter, at: Point, way: float, count: int, rng: random.Random, reach: float = 1.0
) -> None:
    """A spray of sparks thrown from `at` on the screen towards `way` (radians, 0 to the right)."""
    x, y = at
    for _ in range(count):
        t = way + rng.uniform(-0.5, 0.5)
        d = rng.uniform(0.15, reach) * M
        colour = TOOL_HOT if rng.random() < 0.6 else (255, 250, 210)
        px, py = x + math.cos(t) * d, y - math.sin(t) * d
        p.blob(px - 0.06 * M, py - 0.06 * M, px + 0.06 * M, py + 0.06 * M, colour)


def _tool_grinder_window(
    p: Painter, face: Face, s0: float, s1: float, rng: random.Random
) -> Callable[[], None]:
    """What shows through a grinding hull's door from `s0` to `s1` along a wall: a grindstone
    turning in its trough just in from the door, a grinder bent over it on his horsing, and sparks
    flying off the blade he holds to it."""

    def inside() -> None:
        q = _tool_deep
        _tool_floor(p, face, s0, s1, (60, 54, 48))
        cs = (s0 + s1) / 2
        d = 0.9
        x, y = q(face, cs, 0.6, d)
        p.soft([(x - 1.4 * M, y - 1.1 * M, x + 1.4 * M, y + 0.9 * M)], (120, 112, 98), 0.6, 0.5)
        p.polygon(
            [
                q(face, cs - 0.7, 0, d - 0.1),
                q(face, cs + 0.7, 0, d - 0.1),
                q(face, cs + 0.7, 0.35, d - 0.1),
                q(face, cs - 0.7, 0.35, d - 0.1),
            ],
            (84, 66, 48),
        )
        p.ellipse(x - 0.55 * M, y - 0.55 * M, x + 0.55 * M, y + 0.55 * M, TOOL_GRIT)
        p.blob(*_tool_box((x, y), 0.09, 0.09), (90, 80, 66))
        gx, gy = q(face, cs + (0.5 if face.lit else -0.5), 0.0, d - 0.3)
        p.blob(gx - 0.2 * M, gy - 1.0 * M, gx + 0.22 * M, gy - 0.3 * M, TOOL_CLOTH)
        p.blob(gx - 0.13 * M, gy - 1.3 * M, gx + 0.13 * M, gy - 1.0 * M, TOOL_SKIN)
        _tool_sparks(p, (x - 0.35 * M, y - 0.35 * M), math.pi * 0.95, 16, rng, 1.0)

    return inside


# Tools ---------------------------------------------------------------------------------------
def _tool_spade(
    p: Painter, f: Frame, foot: tuple[float, float, float], lean: tuple[float, float], kind: str
) -> None:
    """A new tool standing on its blade at `foot`, its handle leant `lean` (du, dv) over towards
    a wall: a spade or shovel with a pale ash handle and D-grip, a scythe on its bent snath with its
    long blade hung, or a hay fork."""
    u, v, z = foot
    du, dv = lean
    if kind == "scythe":
        top = (u + du, v + dv, z + 1.6)
        _rod3(p, f, (u, v, z), top, 0.05, TOOL_ASH)
        for h in (0.6, 1.05):
            q = (u + du * h / 1.6, v + dv * h / 1.6, z + h)
            _rod3(p, f, q, (q[0] - 0.12, q[1] - 0.12, q[2]), 0.05, shade(TOOL_ASH, 0.85))
        tip = (u + du + 0.55, v + dv - 0.25, z + 1.45)
        mid = (u + du + 0.3, v + dv - 0.12, z + 1.62)
        for a, b in pairwise([top, mid, tip]):
            _rod3(p, f, a, b, 0.09, TOOL_STEEL)
        _rod3(p, f, top, mid, 0.03, shade(TOOL_STEEL, 1.15))
        return
    long = 0.95 if kind == "spade" else 1.15
    grip = (u + du, v + dv, z + long)
    neck = (u + du * 0.3 / long, v + dv * 0.3 / long, z + 0.3)
    _rod3(p, f, neck, grip, 0.045, TOOL_ASH)
    if kind != "fork":
        _rod3(
            p,
            f,
            (grip[0] - 0.06, grip[1] + 0.06, grip[2]),
            (grip[0] + 0.06, grip[1] - 0.06, grip[2]),
            0.04,
            shade(TOOL_ASH, 0.8),
        )
    if kind == "fork":
        for w in (-0.08, 0.0, 0.08):
            _rod3(
                p,
                f,
                (u + w, v - w, z),
                (neck[0] + w * 0.6, neck[1] - w * 0.6, neck[2]),
                0.025,
                TOOL_STEEL,
            )
        return
    wide = 0.1 if kind == "spade" else 0.13
    blade = [
        (u - wide, v + wide, z),
        (u + wide, v - wide, z),
        (neck[0] + wide * 0.9, neck[1] - wide * 0.9, neck[2] - 0.02),
        (neck[0] - wide * 0.9, neck[1] + wide * 0.9, neck[2] - 0.02),
    ]
    p.polygon([f.at(*q) for q in blade], TOOL_STEEL, shade(TOOL_STEEL, 0.72))


def _tool_rack(p: Painter, f: Frame, face: Face, s0: float, s1: float, kinds: str) -> None:
    """A timber rack against a wall from `s0` to `s1` along it with new tools leant along its rail,
    one for each letter of `kinds`: s spade, h shovel, c scythe, f fork."""
    out = 0.45
    for s in (s0, s1):
        u, v = face.ground(s, out)
        _rod3(p, f, (u, v, 0), (u, v, 1.15), 0.09, TOOL_TIMBER)
    a, b = face.ground(s0, out), face.ground(s1, out)
    count = len(kinds)
    names = {"s": "spade", "h": "shovel", "c": "scythe", "f": "fork"}
    lean = (0.0, 0.3) if face.lit else (-0.3, 0.0)
    for i, letter in enumerate(kinds):
        t = (i + 0.5) / count
        s = s0 + (s1 - s0) * t
        u, v = face.ground(s, out + 0.3)
        _tool_spade(p, f, (u, v, 0), lean, names[letter])
    _rod3(p, f, (a[0], a[1], 1.0), (b[0], b[1], 1.0), 0.08, shade(TOOL_TIMBER, 1.1))


def _tool_picks(
    p: Painter, f: Frame, u: float, v: float, z: float, count: int, along: str = "u"
) -> None:
    """A bundle of new pick heads lying side by side at (u, v, z), bound with a band, bright steel
    with their points sharp at both ends."""
    for k in range(count):
        if along == "u":
            a, b = (u - 0.35, v + 0.09 * k, z + 0.06), (u + 0.35, v + 0.09 * k, z + 0.06)
        else:
            a, b = (u + 0.09 * k, v - 0.35, z + 0.06), (u + 0.09 * k, v + 0.35, z + 0.06)
        _rod3(p, f, a, b, 0.07, shade(TOOL_STEEL, 0.9 + 0.06 * (k % 2)))
    if along == "u":
        _rod3(p, f, (u, v - 0.02, z + 0.1), (u, v + 0.09 * count, z + 0.1), 0.05, TOOL_LEATHER)
    else:
        _rod3(p, f, (u - 0.02, v, z + 0.1), (u + 0.09 * count, v, z + 0.1), 0.05, TOOL_LEATHER)


def _tool_handles(
    p: Painter, f: Frame, u: float, v: float, z: float, long: float, count: int
) -> None:
    """A bundle of pale ash handles lying along u at (u, v, z), tied in two places."""
    for k in range(count):
        dv, dz = 0.07 * (k % 4), 0.06 * (k // 4)
        _rod3(
            p,
            f,
            (u, v + dv, z + dz + 0.04),
            (u + long, v + dv, z + dz + 0.04),
            0.06,
            shade(TOOL_ASH, 0.92 + 0.05 * (k % 3)),
        )
    for a in (0.2, long - 0.2):
        _rod3(
            p,
            f,
            (u + a, v - 0.02, z + 0.1),
            (u + a, v + 0.26, z + 0.1),
            0.05,
            shade(TOOL_LEATHER, 0.8),
        )


def _tool_bars(
    p: Painter, f: Frame, u: float, v: float, z: float, long: float, rows: int, cols: int
) -> None:
    """Steel bars come from the rolling mill, dark with mill scale, stacked `rows` high and `cols`
    across along u from (u, v, z)."""
    for r in range(rows):
        for c in range(cols):
            dv, dz = 0.1 * c + 0.05 * (r % 2), 0.08 * r
            tone = shade(TOOL_BAR, 0.9 + 0.12 * ((r + c * 3) % 3) / 2)
            _rod3(p, f, (u, v + dv, z + dz + 0.05), (u + long, v + dv, z + dz + 0.05), 0.08, tone)
            x, y = f.at(u + long, v + dv, z + dz + 0.05)
            p.blob(x - 0.04 * M, y - 0.04 * M, x + 0.04 * M, y + 0.04 * M, shade(TOOL_STEEL, 0.9))


# Things about the yard ---------------------------------------------------------------------------
def _tool_person(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    shirt: RGB = TOOL_SHIRT,
    apron: RGB | None = TOOL_LEATHER,
    cap: RGB = (56, 52, 50),
    arm: str = "down",
) -> None:
    """A workman 1.75 m tall standing at (u, v): dark trousers, a collarless shirt with its sleeves
    rolled, a leather apron to his knees if `apron`, a flat cap; his right arm down, raised with a
    hammer (`arm` "hammer") or holding a tool on his shoulder ("shoulder")."""
    x, y = f.at(u, v)
    m = M
    legs = TOOL_CLOTH
    _bar(p, (x - 0.09 * m, y), (x - 0.09 * m, y - 0.84 * m), 0.15 * m, shade(legs, 0.9))
    _bar(p, (x + 0.09 * m, y), (x + 0.09 * m, y - 0.84 * m), 0.15 * m, shade(legs, 0.72))
    body = [(-0.23, 0.82), (0.23, 0.82), (0.21, 1.44), (-0.21, 1.44)]
    p.polygon([(x + a * m, y - b * m) for a, b in body], shirt)
    p.polygon(
        [
            (x + a * m, y - b * m)
            for a, b in [(0.05, 0.82), (0.23, 0.82), (0.21, 1.44), (0.05, 1.44)]
        ],
        shade(shirt, 0.8),
    )
    if apron is not None:
        bib = [(-0.17, 0.5), (0.17, 0.5), (0.19, 1.2), (0.1, 1.36), (-0.1, 1.36), (-0.19, 1.2)]
        p.polygon([(x + a * m, y - b * m) for a, b in bib], apron)
        p.polygon(
            [
                (x + a * m, y - b * m)
                for a, b in [(0.05, 0.5), (0.17, 0.5), (0.19, 1.2), (0.05, 1.3)]
            ],
            shade(apron, 0.78),
        )
    _bar(p, (x - 0.24 * m, y - 1.4 * m), (x - 0.29 * m, y - 0.9 * m), 0.11 * m, TOOL_SKIN)
    if arm == "hammer":
        _bar(p, (x + 0.22 * m, y - 1.4 * m), (x + 0.42 * m, y - 1.75 * m), 0.11 * m, TOOL_SKIN)
        _bar(p, (x + 0.42 * m, y - 1.75 * m), (x + 0.2 * m, y - 2.05 * m), 0.06 * m, TOOL_ASH)
        _bar(p, (x + 0.12 * m, y - 2.0 * m), (x + 0.3 * m, y - 2.14 * m), 0.12 * m, TOOL_IRON)
    elif arm == "shoulder":
        _bar(p, (x + 0.22 * m, y - 1.4 * m), (x + 0.12 * m, y - 1.15 * m), 0.11 * m, TOOL_SKIN)
        _bar(p, (x - 0.5 * m, y - 1.9 * m), (x + 0.4 * m, y - 1.0 * m), 0.06 * m, TOOL_ASH)
        _bar(p, (x - 0.62 * m, y - 1.75 * m), (x - 0.38 * m, y - 2.05 * m), 0.12 * m, TOOL_STEEL)
    else:
        _bar(
            p,
            (x + 0.24 * m, y - 1.4 * m),
            (x + 0.29 * m, y - 0.9 * m),
            0.11 * m,
            shade(TOOL_SKIN, 0.85),
        )
    p.blob(x - 0.12 * m, y - 1.74 * m, x + 0.12 * m, y - 1.44 * m, TOOL_SKIN)
    p.blob(x - 0.15 * m, y - 1.8 * m, x + 0.15 * m, y - 1.64 * m, cap)


def _tool_trough(p: Painter, f: Frame, u: float, v: float) -> None:
    """A smith's quench trough of iron-bound timber full of black water by his door."""
    at = _straight(0, 0)
    _block(p, f, at, (u - 0.7, u + 0.7), (-v - 0.3, -v + 0.3), (0, 0.55), TOOL_TIMBER, None, 0.7)
    p.polygon(
        [
            f.at(u - 0.6, v - 0.2, 0.5),
            f.at(u + 0.6, v - 0.2, 0.5),
            f.at(u + 0.6, v + 0.2, 0.5),
            f.at(u - 0.6, v + 0.2, 0.5),
        ],
        TOOL_WATER,
    )
    for du in (-0.45, 0.45):
        _rod3(p, f, (u + du, v - 0.31, 0.05), (u + du, v - 0.31, 0.55), 0.06, TOOL_IRON)


def _tool_heap(
    p: Painter, f: Frame, u: float, v: float, r: float, high: float, colour: RGB, rng: random.Random
) -> None:
    """A heap of coke or coal on the ground at (u, v), `r` round and `high`, lumps catching the
    light."""
    steps = 16
    rim = [
        (u + r * math.cos(t), v + r * math.sin(t), 0.0)
        for t in np.linspace(0, 2 * math.pi, steps + 1)[:-1]
    ]
    apex = (u, v, high)
    for a, b in pairwise(rim + rim[:1]):
        _face(p, f, [a, b, apex], colour)
    for _ in range(int(r * r * 10)):
        t, d = rng.uniform(0, 2 * math.pi), rng.uniform(0, 0.9)
        x, y = f.at(u + r * d * math.cos(t), v + r * d * math.sin(t), high * (1 - d))
        q = rng.uniform(0.04, 0.09) * M
        p.blob(x - q, y - q, x + q, y + q, shade(colour, rng.choice((0.7, 1.3, 1.5))))


def _tool_cart(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    load: Callable[[float, float, float], None],
    horse: bool = True,
) -> None:
    """A flat two-wheeled cart standing along u at (u, v), its tail towards -u, carrying what
    `load` puts on its bed (u, v, z of its back left corner), a horse in its shafts if `horse`."""
    at = _straight(u, v)
    body = (96, 74, 54)
    _lux_wheel(p, f, at, 1.5, -0.8, 0.6, (70, 52, 38))
    _block(p, f, at, (0.0, 3.0), (-0.75, 0.75), (0.85, 1.0), body, shade(body, 1.15), 0.7)
    for a in (0.05, 2.95):
        _block(
            p, f, at, (a - 0.05, a + 0.05), (-0.75, 0.75), (1.0, 1.3), shade(body, 0.9), None, 0.7
        )
    load(u + 0.15, v - 0.6, 1.0)
    for side in (-0.55, 0.55):
        _rod3(p, f, at(3.0, side, 0.95), at(5.0, side * 0.8, 1.15), 0.07, (70, 56, 44))
    if horse:
        _lux_horse(p, f, _straight(u + 4.3, v), (120, 84, 56), (46, 36, 30))
    _lux_wheel(p, f, at, 1.5, 0.8, 0.6, (70, 52, 38))


# The small works -------------------------------------------------------------------------------
def tool_works() -> Sprite:
    """A small Sheffield edge-tool works: a low smithy of soot-darkened brick under blue slates
    with its door standing open on the glow of the hearth, a smith in his leather apron at it and
    its square stack smoking; beside it a two-storey finishing shop with the little mesters' long
    window along its upper floor, a taking-in door and lights in its roof; a low grinding hull
    with a grindstone throwing sparks inside, spare grindstones leant on its wall and its steam
    boiler's iron flue; by the shop a rack of new spades, shovels and scythes, and in the yard a
    cart come with steel bars from the mill, taking back bundles of new picks and handles."""
    rng = random.Random(1856)
    p, f = _tool_canvas(13.0, 7.0, 36, 52, 26)
    smithy = (0.0, 7.4, 7.0, 13.6)
    shop = (7.4, 17.4, 7.0, 13.6)
    hull = (18.0, 26.4, 8.0, 13.6)
    lay_ground(
        p,
        f,
        [(1.0, 2.6), (6.0, 1.2), (15.0, 1.4), (19.0, 3.0), (22.5, 6.0), (21.0, 8.0), (2.0, 7.0)],
        "setts",
        seed=3,
    )
    lay_ground(
        p,
        f,
        [(13.5, 2.5), (19.5, 3.4), (24.5, 6.4), (24.0, 8.2), (17.0, 8.0), (12.0, 6.2)],
        "cinders",
        seed=4,
    )
    lay_ground(p, f, [(-0.5, 4.6), (1.6, 1.8), (4.0, 2.4), (2.0, 6.6)], "earth", seed=5)
    _tool_forge_stack(p, f, 2.2, 12.2, 1.5, 4.4, 11.6)
    _tool_smoke(p, f, 2.2, 12.2, 11.6, 0.6)
    lit, side = _tool_walls(p, f, rng, smithy, 4.4)
    _tool_window(p, lit, 1.2, 0.9, 2.8, 1.3, 3, 4)
    _tool_doorway(p, f, lit, 3.7, 2.4, 2.9, _tool_hearth(p, lit, 2.5, 4.9, 2.9), leaf=-1)
    _tool_spill(p, lit, 2.5, 4.9, 3.0)
    _tool_window(p, lit, 6.3, 0.9, 2.8, 1.3, 3, 4, glow=0.55)
    front = _tool_roof_u(p, f, rng, smithy, 4.4, 2.6)
    _tool_louvre(p, f, 4.0, 6.2, 10.3, 7.0)
    lit, side = _tool_walls(p, f, rng, shop, 6.4)
    _tool_window(p, lit, 1.4, 0.9, 2.8, 1.5, 3, 4)
    _tool_window(p, lit, 4.2, 0.9, 2.8, 1.5, 3, 4, glow=0.35)
    _pane(p, lit, 7.4, 8.6, 0, 2.3, shade(TOOL_BRICK, 0.5))
    _pane(p, lit, 7.48, 8.6, 0, 2.25, TOOL_PAINT)
    _ledge(p, lit, 7.2, 8.8, 2.6, 0.25, 0.12, TOOL_STONE)
    _ledge(p, lit, 0, 10.0, 3.4, 0.1, 0.18, TOOL_STONE)
    _tool_long_window(p, lit, 0.6, 6.4, 4.0, 5.7, 3)
    _tool_taking_in(p, lit, 8.2, 3.8, 5.7)
    _tool_window(p, side, 1.7, 0.9, 2.8, 1.4, 3, 4)
    _tool_window(p, side, 4.9, 0.9, 2.8, 1.4, 3, 4)

    def loft(end: Face) -> None:
        _tool_long_window(p, end, 1.2, 5.4, 4.0, 5.7, 2)

    front = _tool_roof_u(p, f, rng, shop, 6.4, 3.0, gable=loft)
    _tool_rooflights(p, f, front, [1.6, 4.4, 7.2], 1.2, 1.2, 2.9)
    _tool_iron_flue(p, f, 25.0, 12.4, 3.5, 11.0)
    _tool_smoke(p, f, 25.0, 12.4, 11.3, 0.45, 2)
    lit, side = _tool_walls(p, f, rng, hull, 3.6)
    _tool_window(p, lit, 1.6, 1.0, 3.0, 1.8, 3, 3)
    _tool_doorway(p, f, lit, 4.4, 1.6, 2.5, _tool_grinder_window(p, lit, 3.6, 5.2, rng), leaf=0)
    _tool_window(p, lit, 7.0, 1.0, 3.0, 1.8, 3, 3)
    _tool_window(p, side, 2.8, 1.0, 3.0, 2.2, 4, 3)
    _tool_roof_u(p, f, rng, hull, 3.6, 2.0)
    _tool_rack(p, f, Face(f, shop[0], shop[2], True), 2.4, 4.6, "shcshcs")
    _tool_leant_stones(p, f, Face(f, hull[0], hull[2], True), 0.9, 2)
    _tool_stone_pile(p, f, 21.6, 5.2, 2)
    _tool_trough(p, f, 1.4, 5.6)
    _tool_heap(p, f, 15.2, 4.8, 1.1, 0.8, TOOL_COKE, rng)

    def load(u: float, v: float, z: float) -> None:
        _tool_bars(p, f, u, v + 0.1, z, 2.7, 2, 6)
        _tool_picks(p, f, u + 0.9, v + 0.75, z + 0.18, 5)
        _tool_handles(p, f, u + 0.1, v + 0.95, z, 2.4, 8)

    _tool_person(p, f, 3.2, 5.0, arm="hammer")
    _tool_cart(p, f, 3.0, 2.4, load)
    _tool_person(p, f, 11.4, 4.2, apron=None, shirt=(150, 140, 120), arm="shoulder")
    return _tool_done(p)


# The crucible melting shop -----------------------------------------------------------------------
TOOL_CLAY: RGB = (214, 208, 194)


def _tool_crucible_stack(
    p: Painter, f: Frame, u: float, v: float, z0: float, z1: float, rng: random.Random
) -> None:
    """One of the short square stacks of a crucible melting shop, rising out of its back wall over
    a pair of melting holes: 1.6 m of brick a side narrowing a little as it climbs, a band of
    stone and a corbelled iron-bound top black with soot, the heat shimmering pale over its
    mouth."""
    h0, h1 = 0.8, 0.68
    at = _straight(0, 0)
    top = z1 - 0.55
    lit_q = [
        (u - h0, v - h0, z0),
        (u + h0, v - h0, z0),
        (u + h1, v - h1, top),
        (u - h1, v - h1, top),
    ]
    side_q = [
        (u + h0, v - h0, z0),
        (u + h0, v + h0, z0),
        (u + h1, v + h1, top),
        (u + h1, v - h1, top),
    ]
    _face(p, f, lit_q, TOOL_BRICK, 0.75)
    _face(p, f, side_q, TOOL_BRICK, 0.75)
    for z in np.arange(z0 + 0.3, top, 0.28):
        t = (z - z0) / (top - z0)
        h = h0 + (h1 - h0) * t
        _rod3(p, f, (u - h, v - h, z), (u + h, v - h, z), 0.025, shade(TOOL_BRICK, 0.72))
        _rod3(p, f, (u + h, v - h, z), (u + h, v + h, z), 0.025, shade(TOOL_BRICK, 0.6))
    for _ in range(4):
        z = z0 + rng.uniform(0.3, top - z0 - 0.3)
        s = rng.uniform(-0.5, 0.5)
        _rod3(
            p,
            f,
            (u + s, v - h0 + 0.02, z),
            (u + s + 0.25, v - h0 + 0.02, z),
            0.07,
            shade(TOOL_BRICK, rng.choice((0.82, 1.15))),
        )
    band = top - 1.1
    hb = h0 + (h1 - h0) * (band - z0) / (top - z0)
    _block(
        p,
        f,
        at,
        (u - hb - 0.05, u + hb + 0.05),
        (-v - hb - 0.05, -v + hb + 0.05),
        (band, band + 0.22),
        TOOL_STONE,
        shade(TOOL_STONE, 1.05),
        0.75,
    )
    glaze_lit = [
        (u - h1, v - h1, top - 1.6),
        (u + h1, v - h1, top - 1.6),
        (u + h1, v - h1, top),
        (u - h1, v - h1, top),
    ]
    p.glaze([f.at(*q) for q in glaze_lit], TOOL_SOOT, 0.35)
    glaze_side = [
        (u + h1, v - h1, top - 1.6),
        (u + h1, v + h1, top - 1.6),
        (u + h1, v + h1, top),
        (u + h1, v - h1, top),
    ]
    p.glaze([f.at(*q) for q in glaze_side], TOOL_SOOT, 0.35)
    _block(
        p,
        f,
        at,
        (u - h1 - 0.12, u + h1 + 0.12),
        (-v - h1 - 0.12, -v + h1 + 0.12),
        (top, top + 0.3),
        shade(TOOL_BRICK, 0.6),
        None,
        0.75,
    )
    _block(
        p,
        f,
        at,
        (u - h1 - 0.06, u + h1 + 0.06),
        (-v - h1 - 0.06, -v + h1 + 0.06),
        (top + 0.3, z1),
        (46, 42, 42),
        (40, 34, 32),
        0.75,
    )
    for zz in (top + 0.38, z1 - 0.08):
        _rod3(
            p,
            f,
            (u - h1 - 0.07, v - h1 - 0.07, zz),
            (u + h1 + 0.07, v - h1 - 0.07, zz),
            0.05,
            (78, 76, 78),
        )
    mouth = [
        (u - h1 + 0.12, v - h1 + 0.12, z1),
        (u + h1 - 0.12, v - h1 + 0.12, z1),
        (u + h1 - 0.12, v + h1 - 0.12, z1),
        (u - h1 + 0.12, v + h1 - 0.12, z1),
    ]
    p.polygon([f.at(*q) for q in mouth], (30, 22, 20))
    rim = [
        (u - h1 + 0.12, v + h1 - 0.12, z1),
        (u + h1 - 0.12, v + h1 - 0.12, z1),
        (u + h1 - 0.25, v + h1 - 0.3, z1),
        (u - h1 + 0.25, v + h1 - 0.3, z1),
    ]
    p.polygon([f.at(*q) for q in rim], (190, 84, 40))


def _tool_haze(p: Painter, f: Frame, u: float, v: float, z: float, rng: random.Random) -> None:
    """The pale haze of heat and thin smoke rising over a crucible stack and drifting off."""
    x, y = f.at(u, v, z)
    blobs = []
    for k in range(3):
        r = 0.55 + 0.3 * k
        dx, dy = 0.25 * k + rng.uniform(-0.1, 0.2), -0.7 - 1.0 * k
        blobs.append((x + (dx - r) * M, y + (dy - r) * M, x + (dx + r) * M, y + (dy + r * 0.8) * M))
    p.soft(blobs, (178, 172, 170), 0.42, 0.35)


def _tool_pot(p: Painter, f: Frame, u: float, v: float, z: float = 0.0, lid: bool = True) -> None:
    """A crucible of white fireclay 0.5 m tall standing at (u, v, z), bellied like a barrel, its lid
    on."""
    _cylinder(p, f, (u, v, z), (u, v, z + 0.22), 0.16, TOOL_CLAY, r1=0.2, steps=10)
    _cylinder(
        p,
        f,
        (u, v, z + 0.22),
        (u, v, z + 0.46),
        0.2,
        TOOL_CLAY,
        r1=0.17,
        cap=shade(TOOL_CLAY, 0.8),
        steps=10,
    )
    if lid:
        _cylinder(
            p,
            f,
            (u, v, z + 0.46),
            (u, v, z + 0.52),
            0.18,
            shade(TOOL_CLAY, 0.95),
            cap=shade(TOOL_CLAY, 1.04),
            steps=10,
        )


def _tool_pots(p: Painter, f: Frame, u: float, v: float, rows: int, cols: int) -> None:
    """New crucibles set out to dry on a plank in rows from (u, v), the back row first."""
    at = _straight(0, 0)
    _block(
        p,
        f,
        at,
        (u - 0.3, u + 0.45 * cols),
        (-(v + 0.45 * rows) + 0.15, -v + 0.3),
        (0, 0.08),
        TOOL_TIMBER,
        shade(TOOL_TIMBER, 1.15),
        0.7,
    )
    for r in reversed(range(rows)):
        for c in range(cols):
            _tool_pot(p, f, u + 0.45 * c, v + 0.45 * r, 0.08, lid=(r + c) % 3 != 0)


def _tool_melting_floor(
    p: Painter, face: Face, s0: float, s1: float, rng: random.Random
) -> Callable[[], None]:
    """What shows through a melting shop's door from `s0` to `s1` along a wall: its brick floor
    with the square mouths of the melting holes let into it, their covers off and the white heat
    of the furnaces glaring up, a teemer with his tongs drawing a crucible."""

    def inside() -> None:
        _tool_floor(p, face, s0, s1, (86, 52, 40))
        for k, d in enumerate((1.0, 2.5)):
            for j in range(3):
                s = s0 - d + 0.4 + 1.0 * j if face.lit else s0 + d + 0.4 + 1.0 * j
                hole = [
                    (s, 0.0, -d),
                    (s + 0.55, 0.0, -d),
                    (s + 0.55, 0.0, -d - 0.55),
                    (s, 0.0, -d - 0.55),
                ]
                x, y = face.at(s + 0.27, 0.0, -d - 0.27)
                p.soft([(x - 1.0 * M, y - 0.8 * M, x + 1.0 * M, y + 0.6 * M)], TOOL_GLOW, 0.7, 0.4)
                p.polygon([face.at(*c) for c in hole], (255, 236, 170) if (k + j) % 2 else TOOL_HOT)
        tx, ty = face.at((s0 + s1) / 2 + (0.3 if face.lit else -0.3), 0.0, -0.6)
        p.blob(tx - 0.2 * M, ty - 1.4 * M, tx + 0.2 * M, ty - 0.2 * M, TOOL_GLOOM)
        p.blob(tx - 0.13 * M, ty - 1.7 * M, tx + 0.13 * M, ty - 1.4 * M, (60, 44, 36))

    return inside


# Walls round the yard -----------------------------------------------------------------------------
def _tool_yard_wall(
    p: Painter, f: Frame, rng: random.Random, u0: float, u1: float, v: float, high: float = 2.0
) -> None:
    """A brick wall round the works yard along u from `u0` to `u1` at `v`, 0.35 m thick, under a
    coping of stone, its piers every 3 m."""
    lit, _ = _hall(p, f, (u0, u1, v - 0.35, v), 0, high, TOOL_BRICK, shade(TOOL_BRICK, 1.1))
    _brickwork(p, Wall(lit, u1 - u0, high), 0.3, high, TOOL_BRICK, rng)
    _tool_soot(p, lit, 0, u1 - u0, 0.3, high, 0.25)
    _pane(p, lit, 0, u1 - u0, 0, 0.3, shade(TOOL_BRICK, 0.7))
    for s in np.arange(0.0, u1 - u0 + 0.01, 3.0):
        _hall(
            p, f, (u0 + s - 0.2, u0 + s + 0.2, v - 0.5, v), 0, high + 0.1, shade(TOOL_BRICK, 1.04)
        )
    _hall(
        p,
        f,
        (u0 - 0.06, u1 + 0.06, v - 0.45, v + 0.08),
        high,
        high + 0.16,
        TOOL_STONE,
        shade(TOOL_STONE, 1.1),
    )


def _tool_pier(p: Painter, f: Frame, u: float, v: float, high: float = 3.0) -> None:
    """A gate pier of brick 0.8 m square on a stone plinth under a stone cap and ball."""
    _hall(
        p, f, (u - 0.45, u + 0.45, v - 0.45, v + 0.45), 0, 0.4, TOOL_STONE, shade(TOOL_STONE, 1.08)
    )
    lit, side = _hall(p, f, (u - 0.4, u + 0.4, v - 0.4, v + 0.4), 0.4, high - 0.3, TOOL_BRICK)
    for face in (lit, side):
        for z in np.arange(0.6, high - 0.35, 0.3):
            _rod(p, face, (0, z), (0.8, z), 0.025, shade(TOOL_BRICK, 0.72))
    _hall(
        p,
        f,
        (u - 0.52, u + 0.52, v - 0.52, v + 0.52),
        high - 0.3,
        high,
        TOOL_STONE,
        shade(TOOL_STONE, 1.08),
    )
    x, y = f.at(u, v, high + 0.25)
    p.ellipse(x - 0.28 * M, y - 0.28 * M, x + 0.28 * M, y + 0.28 * M, TOOL_STONE)
    p.blob(x - 0.16 * M, y - 0.2 * M, x - 0.02 * M, y - 0.06 * M, shade(TOOL_STONE, 1.15))


def _tool_gate(p: Painter, f: Frame, u: float, v: float, wide: float, swing: float) -> None:
    """A leaf of a wrought-iron gate hung at (u, v), `wide` long, swung `swing` radians in from the
    line of the wall: bars with spear tops between two rails."""
    c, s = math.cos(swing), math.sin(swing)

    def at(a: float, z: float) -> tuple[float, float, float]:
        return (u + a * c, v + a * s, z)

    for z in (0.2, 1.5):
        _rod3(p, f, at(0, z), at(wide, z), 0.06, TOOL_IRON)
    for a in np.arange(0.05, wide, 0.14):
        _rod3(p, f, at(a, 0.1), at(a, 1.75), 0.035, TOOL_IRON)


def _tool_lamp(p: Painter, f: Frame, u: float, v: float, z: float = 0.0) -> None:
    """A gas lamp on a cast-iron post 3 m tall."""
    _rod3(p, f, (u, v, z), (u, v, z + 0.4), 0.22, TOOL_IRON)
    _rod3(p, f, (u, v, z + 0.4), (u, v, z + 2.6), 0.1, TOOL_IRON)
    x, y = f.at(u, v, z + 2.6)
    m = M
    p.polygon(
        [
            (x - 0.18 * m, y),
            (x + 0.18 * m, y),
            (x + 0.26 * m, y - 0.55 * m),
            (x - 0.26 * m, y - 0.55 * m),
        ],
        (244, 226, 170),
    )
    p.polygon(
        [(x - 0.34 * m, y - 0.55 * m), (x + 0.34 * m, y - 0.55 * m), (x, y - 0.85 * m)], TOOL_IRON
    )


def _tool_trestle_bars(
    p: Painter, f: Frame, u: float, v: float, long: float, rows: int, cols: int
) -> None:
    """Steel bars stacked on two timber trestles along u from (u, v)."""
    at = _straight(0, 0)
    for a in (0.4, long - 0.4):
        _block(
            p,
            f,
            at,
            (u + a - 0.1, u + a + 0.1),
            (-v - 0.1 * cols - 0.1, -v + 0.15),
            (0, 0.6),
            TOOL_TIMBER,
            shade(TOOL_TIMBER, 1.1),
            0.7,
        )
    _tool_bars(p, f, u, v - 0.05, 0.6, long, rows, cols)


def _tool_crate(p: Painter, f: Frame, u: float, v: float, tools: str) -> None:
    """An open crate of new tools ready to go: spades (s) or scythe blades (c) packed in straw,
    their handles or bright edges showing over its sides."""
    at = _straight(0, 0)
    wood = (176, 140, 96)
    _block(p, f, at, (u, u + 1.1), (-v - 0.7, -v), (0, 0.55), wood, None, 0.72)
    p.polygon(
        [
            f.at(u + 0.05, v + 0.05, 0.5),
            f.at(u + 1.05, v + 0.05, 0.5),
            f.at(u + 1.05, v + 0.65, 0.5),
            f.at(u + 0.05, v + 0.65, 0.5),
        ],
        (214, 190, 120),
    )
    for k in range(6):
        a = u + 0.12 + 0.16 * k
        if tools == "s":
            _rod3(p, f, (a, v + 0.35, 0.5), (a + 0.05, v + 0.3, 1.25), 0.045, TOOL_ASH)
            _rod3(
                p,
                f,
                (a - 0.04, v + 0.28, 1.25),
                (a + 0.1, v + 0.32, 1.25),
                0.04,
                shade(TOOL_ASH, 0.8),
            )
        else:
            _rod3(p, f, (a, v + 0.2, 0.52), (a + 0.08, v + 0.5, 0.75), 0.06, TOOL_STEEL)
    for z in (0.15, 0.42):
        _rod3(p, f, (u, v - 0.01, z), (u + 1.1, v - 0.01, z), 0.04, shade(wood, 0.7))


# The big works ---------------------------------------------------------------------------------
def big_tool_works() -> Sprite:
    """A Sheffield steel and edge-tool works round a cobbled courtyard: at its back the crucible
    melting shop of soot-black brick with its row of eight short square stacks shimmering with
    heat and its door open on the white glare of the melting holes, new crucibles drying by it; on
    the left a two-storey forge and finishing shop, its counting house at the front, its forges
    glowing into the yard and the long windows of the little mesters over them; on the right the
    grinding hull with spare grindstones leant on its wall and its boiler's iron flue; a brick
    wall and gate piers across the front, a cart of steel bars coming in through the gate, steel
    bars on trestles, crates of new spades and scythes and smiths about the yard."""
    rng = random.Random(1850)
    p, f = _tool_canvas(18.0, 15.0, 44, 64, 34)
    melt = (5.0, 37.0, 23.0, 30.0)
    wing = (0.0, 7.5, 6.0, 23.0)
    hull = (29.0, 36.0, 6.0, 22.6)
    lay_ground(
        p,
        f,
        [(7.6, 6.2), (29.0, 6.2), (29.0, 22.8), (7.6, 22.8)],
        "setts",
        kerb=False,
        fray=0.3,
        seed=11,
    )
    lay_ground(p, f, [(12.0, 1.0), (17.5, 1.5), (18.5, 6.4), (12.5, 6.4)], "setts", seed=12)
    lay_ground(
        p,
        f,
        [(9.0, 0.0), (21.0, 0.5), (24.0, 3.5), (21.0, 6.0), (8.0, 5.5), (6.5, 2.5)],
        "earth",
        seed=13,
    )
    lay_ground(p, f, [(30.0, 21.5), (37.5, 21.0), (38.5, 24.5), (36.0, 23.0)], "cinders", seed=14)
    lay_ground(p, f, [(36.2, 9.0), (38.0, 8.0), (38.5, 18.0), (36.2, 19.5)], "earth", seed=15)
    for k, u in enumerate(np.arange(8.6, 36.0, 3.6)):
        _tool_crucible_stack(p, f, u, 29.3, 5.2, 12.4 + 0.2 * (k % 2), rng)
    for k, u in enumerate(np.arange(8.6, 36.0, 3.6)):
        if k % 3 != 1:
            _tool_haze(p, f, u, 29.3, 12.6, rng)
    lit, side = _tool_walls(p, f, rng, melt, 5.6)
    for s in (5.0, 8.4, 18.6, 22.0, 25.4, 28.8):
        _tool_window(p, lit, s, 1.2, 4.6, 1.6, 3, 5, glow=0.35 if s in (8.4, 22.0) else 0.0)
    _tool_doorway(p, f, lit, 13.5, 2.6, 3.4, _tool_melting_floor(p, lit, 12.2, 14.8, rng), leaf=1)
    _tool_spill(p, lit, 12.2, 14.8, 2.4)
    _tool_window(p, side, 2.2, 1.2, 4.6, 1.5, 3, 5)
    _tool_window(p, side, 4.8, 1.2, 4.6, 1.5, 3, 5)
    _tool_roof_u(p, f, rng, melt, 5.6, 2.6)
    _tool_louvre(p, f, 11.0, 30.0, 26.5, 8.2, 1.2)
    _tool_pots(p, f, 16.6, 21.0, 2, 6)
    _tool_heap(p, f, 25.5, 21.2, 1.2, 0.9, TOOL_COKE, rng)
    _tool_person(p, f, 15.6, 20.4, arm="down")
    lit, side = _tool_walls(p, f, rng, wing, 6.2)
    _tool_window(p, side, 1.6, 0.9, 2.8, 1.5, 3, 4)
    _tool_doorway(p, f, side, 4.6, 2.3, 2.9, _tool_hearth(p, side, 3.45, 5.75, 2.9), leaf=1)
    _tool_spill(p, side, 3.45, 5.75, 2.8)
    _tool_window(p, side, 7.6, 0.9, 2.8, 1.5, 3, 4, glow=0.5)
    _tool_doorway(p, f, side, 10.6, 2.3, 2.9, _tool_hearth(p, side, 9.45, 11.75, 2.9), leaf=1)
    _tool_spill(p, side, 9.45, 11.75, 2.8)
    _tool_window(p, side, 13.6, 0.9, 2.8, 1.5, 3, 4)
    _tool_window(p, side, 15.8, 0.9, 2.8, 1.3, 3, 4)
    _ledge(p, side, 0, 17.0, 3.3, 0.1, 0.18, TOOL_STONE)
    _tool_long_window(p, side, 0.8, 16.2, 3.9, 5.5, 7)
    _ledge(p, lit, 0, 7.5, 3.3, 0.1, 0.18, TOOL_STONE)
    _tool_window(p, lit, 1.6, 4.0, 5.5, 1.3, 3, 3)
    _tool_window(p, lit, 5.9, 4.0, 5.5, 1.3, 3, 3)
    _tool_window(p, lit, 1.6, 0.9, 2.6, 1.3, 3, 3)
    _tool_window(p, lit, 5.9, 0.9, 2.6, 1.3, 3, 3)
    _pane(p, lit, 3.2, 4.3, 0, 2.4, shade(TOOL_BRICK, 0.5))
    _pane(p, lit, 3.28, 4.3, 0.1, 2.35, (40, 62, 52))
    _ledge(p, lit, 3.0, 4.5, 2.75, 0.3, 0.14, TOOL_STONE)
    _hall(p, f, (3.0, 4.5, 5.2, 6.0), 0, 0.12, TOOL_STONE, shade(TOOL_STONE, 1.08))

    def wing_gable(face: Face) -> None:
        _tool_window(p, face, 3.75, 6.6, 7.8, 0.9, 2, 2)

    _, right = _tool_roof_v(p, f, rng, wing, 6.2, 2.8, gable=wing_gable)
    _tool_rooflights(p, f, right, [3.0, 8.0, 13.0], 1.2, 1.0, 2.6)
    _tool_lamp(p, f, 5.5, 4.6)
    _tool_trestle_bars(p, f, 20.0, 16.0, 3.0, 3, 6)
    _tool_crate(p, f, 9.6, 16.6, "s")
    _tool_crate(p, f, 9.6, 15.3, "c")
    _tool_rack(p, f, side, 12.6, 15.0, "shcshcs")
    _tool_trough(p, f, 9.0, 11.0)
    _tool_person(p, f, 9.6, 8.8, arm="hammer")
    _tool_person(p, f, 22.0, 14.0, apron=None, shirt=(160, 148, 124), arm="shoulder")
    _tool_stone_pile(p, f, 26.4, 10.4, 3)
    _tool_stone_pile(p, f, 24.6, 9.6, 1)
    _tool_iron_flue(p, f, 34.6, 21.4, 3.0, 11.0)
    _tool_smoke(p, f, 34.6, 21.4, 11.3, 0.45, 2)
    lit, side = _tool_walls(p, f, rng, hull, 3.8)
    _tool_window(p, side, 1.8, 1.0, 3.1, 2.0, 4, 3)
    _tool_window(p, side, 5.8, 1.0, 3.1, 2.0, 4, 3)
    _tool_doorway(p, f, side, 9.0, 1.6, 2.6, _tool_grinder_window(p, side, 8.2, 9.8, rng), leaf=0)
    _tool_window(p, side, 12.4, 1.0, 3.1, 2.0, 4, 3)
    _tool_window(p, lit, 3.5, 1.0, 3.1, 2.4, 4, 3)

    def hull_gable(face: Face) -> None:
        _tool_window(p, face, 3.5, 4.2, 5.1, 0.8, 2, 2)

    _tool_roof_v(p, f, rng, hull, 3.8, 2.0, gable=hull_gable)
    _tool_leant_stones(p, f, side, 3.6, 2)
    _tool_leant_stones(p, f, side, 11.0, 1)
    _tool_yard_wall(p, f, rng, 7.5, 12.6, 6.2)
    _tool_yard_wall(p, f, rng, 18.0, 29.0, 6.2)
    _tool_gate(p, f, 13.0, 6.0, 2.1, 1.25)
    _tool_gate(p, f, 17.6, 6.0, -2.1, -1.25)
    _tool_pier(p, f, 12.6, 6.0)
    _tool_pier(p, f, 18.0, 6.0)

    def load(u: float, v: float, z: float) -> None:
        _tool_bars(p, f, u, v + 0.1, z, 2.7, 2, 6)
        _tool_handles(p, f, u + 0.2, v + 0.95, z, 2.3, 6)

    _tool_cart(p, f, 11.4, 3.4, load)
    _tool_person(p, f, 19.6, 2.4, apron=None, shirt=(120, 110, 96), arm="down")
    return _tool_done(p)


# The grand office front ----------------------------------------------------------------------------
TOOL_ASHLAR: RGB = (200, 186, 154)
TOOL_LEAD: RGB = (96, 108, 116)


def _tool_ashlar(
    p: Painter,
    face: Face,
    s0: float,
    s1: float,
    z0: float,
    z1: float,
    rng: random.Random,
    course: float = 0.42,
    groove: float = 0.035,
) -> None:
    """Courses of dressed sandstone over a wall from `s0` to `s1` and `z0` to `z1`, each block its
    own shade, with the joints between them; deep-grooved rustication with a wide `groove`."""
    _pane(p, face, s0, s1, z0, z1, TOOL_ASHLAR)
    z = z0
    row = 0
    while z < z1 - 0.05:
        top = min(z + course, z1)
        s = s0 - (0.45 if row % 2 else 0.0)
        while s < s1:
            a, b = max(s, s0), min(s + 0.9, s1)
            if b - a > 0.05 and rng.random() < 0.55:
                _pane(
                    p,
                    face,
                    a + 0.02,
                    b - 0.02,
                    z + 0.02,
                    top - 0.02,
                    TOOL_ASHLAR,
                    k=rng.choice((0.93, 0.97, 1.03, 1.06)),
                )
            if s > s0 and groove < 0.05:
                _rod(p, face, (s, z), (s, top), 0.025, shade(TOOL_ASHLAR, 0.8))
            s += 0.9
        _rod(
            p,
            face,
            (s0, top),
            (s1, top),
            groove,
            shade(TOOL_ASHLAR, 0.62 if groove > 0.05 else 0.8),
        )
        z, row = top, row + 1


def _tool_sash(
    p: Painter,
    face: Face,
    s: float,
    z0: float,
    z1: float,
    wide: float,
    head: str = "flat",
    round_top: bool = False,
) -> None:
    """A tall sash window `wide` across about `s` from its sill `z0` to `z1`, in a moulded stone
    architrave, with six panes to a sash and the sky in its upper panes; under a cornice, a
    pediment or a keystone as `head` says, round-headed if `round_top`."""
    s0, s1 = s - wide / 2, s + wide / 2
    r = wide / 2
    if round_top:
        _flat_on(p, face, _arched(s0 - 0.18, s1 + 0.18, z0 - 0.05, z1 - r, r + 0.18), TOOL_ASHLAR)
        _flat_on(p, face, _arched(s0, s1, z0, z1 - r, r), shade(TOOL_ASHLAR, 0.4))
        glass = _arched(s0 + 0.08, s1 - 0.06, z0 + 0.05, z1 - r, r - 0.07)
    else:
        _pane(p, face, s0 - 0.18, s1 + 0.18, z0 - 0.05, z1 + 0.18, TOOL_ASHLAR)
        _pane(p, face, s0, s1, z0, z1, shade(TOOL_ASHLAR, 0.4))
        glass = [
            (s0 + 0.08, z0 + 0.05),
            (s1 - 0.06, z0 + 0.05),
            (s1 - 0.06, z1 - 0.05),
            (s0 + 0.08, z1 - 0.05),
        ]
    _flat_on(p, face, glass, (240, 236, 226))
    inner = [
        (a + (0.05 if a < s else -0.05), zz + (0.05 if zz < (z0 + z1) / 2 else -0.05))
        for a, zz in glass
    ]
    _flat_on(p, face, inner, TOOL_GLASS)
    g0, g1 = s0 + 0.13, s1 - 0.11
    top = z1 - (r if round_top else 0.1)
    p.polygon(
        [face.at(g0, top), face.at(g0 + (g1 - g0) * 0.6, top), face.at(g0, top - (top - z0) * 0.4)],
        face.tone(shade(TOOL_GLASS, 1.6)),
    )
    meet = (z0 + top) / 2
    _rod(p, face, (g0, meet), (g1, meet), 0.07, (240, 236, 226))
    for k in (1, 2):
        x = g0 + (g1 - g0) * k / 3
        _rod(p, face, (x, z0 + 0.05), (x, top), 0.035, (240, 236, 226))
    for zz in (z0 + (meet - z0) / 2, meet + (top - meet) / 2):
        _rod(p, face, (g0, zz), (g1, zz), 0.035, (240, 236, 226))
    _ledge(p, face, s0 - 0.25, s1 + 0.25, z0 + 0.02, 0.14, 0.12, TOOL_ASHLAR)
    if head == "cornice":
        _ledge(p, face, s0 - 0.3, s1 + 0.3, z1 + 0.45, 0.18, 0.16, TOOL_ASHLAR)
        _pane(p, face, s0 - 0.18, s1 + 0.18, z1 + 0.18, z1 + 0.3, TOOL_ASHLAR, k=0.92)
    elif head == "pediment":
        a = face.at
        p.polygon(
            [a(s0 - 0.32, z1 + 0.3), a(s1 + 0.32, z1 + 0.3), a(s, z1 + 0.85)],
            face.tone(TOOL_ASHLAR, 1.04),
        )
        p.polygon(
            [a(s0 - 0.1, z1 + 0.36), a(s1 + 0.1, z1 + 0.36), a(s, z1 + 0.72)],
            face.tone(TOOL_ASHLAR, 0.86),
        )
        _ledge(p, face, s0 - 0.32, s1 + 0.32, z1 + 0.32, 0.14, 0.1, TOOL_ASHLAR)
    elif head == "key" and not round_top:
        _pane(p, face, s - 0.16, s + 0.16, z1 - 0.1, z1 + 0.3, TOOL_ASHLAR, o=0.03, k=1.06)
    if round_top:
        _pane(p, face, s - 0.15, s + 0.15, z1 - 0.12, z1 + 0.24, TOOL_ASHLAR, o=0.03, k=1.06)


def _tool_hipped(
    p: Painter,
    f: Frame,
    rng: random.Random,
    ground: tuple[float, float, float, float],
    z: float,
    rise: float,
    inset: float = 0.4,
) -> Slope:
    """A hipped roof of slates over a block behind its parapet, its eaves `inset` in from the walls
    at `z`, rising `rise` to a ridge along u. Its front plane."""
    u0, u1, v0, v1 = ground
    a0, a1, b0, b1 = u0 + inset, u1 - inset, v0 + inset, v1 - inset
    long, deep = a1 - a0, b1 - b0
    reach = deep / 2
    k = rise / reach
    hips = ((0.0, 0.0), (reach, reach), (long - reach, reach), (long, 0.0))
    ends = ((0.0, 0.0), (reach, reach), (deep, 0.0))
    front = Slope((a0, b0, z), (1, 0), (0, 1), k, long, hips)
    back = Slope((a1, b1, z), (-1, 0), (0, -1), k, long, hips)
    right = Slope((a1, b0, z), (0, 1), (-1, 0), k, deep, ends)
    left = Slope((a0, b1, z), (0, -1), (1, 0), k, deep, ends)
    _roof_plane(p, f, back, shade(TOOL_SLATE, 0.62), "slate", rng)
    _roof_plane(p, f, left, shade(TOOL_SLATE, 0.86), "slate", rng)
    _roof_plane(p, f, front, TOOL_SLATE, "slate", rng)
    _roof_plane(p, f, right, shade(TOOL_SLATE, SHADED), "slate", rng)
    _caps(p, f, front, TOOL_SLATE)
    _caps(p, f, right, shade(TOOL_SLATE, SHADED))
    return front


def _tool_stone_stack(
    p: Painter, f: Frame, u: float, v: float, z0: float, z1: float, pots: int = 3
) -> None:
    """A chimney stack of dressed stone on an office roof, a moulded cap and its clay pots."""
    at = _straight(0, 0)
    w = 0.42 * pots
    _block(p, f, at, (u - w, u + w), (-v - 0.4, -v + 0.4), (z0, z1), TOOL_ASHLAR, None, 0.75)
    _block(
        p,
        f,
        at,
        (u - w - 0.1, u + w + 0.1),
        (-v - 0.5, -v + 0.5),
        (z1, z1 + 0.25),
        shade(TOOL_ASHLAR, 0.95),
        shade(TOOL_ASHLAR, 1.05),
        0.75,
    )
    for k in range(pots):
        pu = u - w + 0.42 + 0.84 * k
        _cylinder(
            p,
            f,
            (pu, v, z1 + 0.25),
            (pu, v, z1 + 0.75),
            0.15,
            (168, 92, 64),
            r1=0.12,
            cap=(40, 32, 30),
            steps=8,
        )


def _tool_cupola(p: Painter, f: Frame, u: float, v: float, z: float) -> None:
    """The works' bell cupola astride the roof: a square base of stone, an eight-sided timber
    lantern painted white with dark round-headed openings and the bell glinting in one, under a
    lead dome with a ball finial and a vane."""
    at = _straight(0, 0)
    _block(
        p,
        f,
        at,
        (u - 1.1, u + 1.1),
        (-v - 1.1, -v + 1.1),
        (z - 1.5, z + 0.7),
        TOOL_ASHLAR,
        shade(TOOL_ASHLAR, 1.05),
        0.75,
    )
    _block(
        p,
        f,
        at,
        (u - 1.2, u + 1.2),
        (-v - 1.2, -v + 1.2),
        (z + 0.7, z + 0.9),
        shade(TOOL_ASHLAR, 0.95),
        shade(TOOL_ASHLAR, 1.06),
        0.75,
    )
    paint = (232, 228, 216)
    r, h0, h1 = 0.85, z + 0.9, z + 2.7
    _cylinder(p, f, (u, v, h0), (u, v, h1), r, paint, steps=8)
    for t in np.linspace(0, 2 * math.pi, 9)[:-1]:
        c, s = math.cos(t + math.pi / 8), math.sin(t + math.pi / 8)
        n = (c, s, 0.0)
        if n[0] - n[1] <= 0.15:
            continue

        def on(w: float, h: float, c: float = c, s: float = s) -> tuple[float, float, float]:
            return (u + r * 1.01 * c - s * w, v + r * 1.01 * s + c * w, h)

        opening = [on(-0.18, h0 + 0.3), on(0.18, h0 + 0.3), on(0.18, h1 - 0.65)]
        opening += [
            on(0.18 * math.cos(a), h1 - 0.65 + 0.18 * math.sin(a))
            for a in np.linspace(0, math.pi, 6)
        ]
        opening += [on(-0.18, h1 - 0.65)]
        p.polygon([f.at(*q) for q in opening], (34, 30, 30))
    bx, by = f.at(u + 0.6, v - 0.6, h0 + 0.9)
    p.blob(bx - 0.13 * M, by - 0.18 * M, bx + 0.13 * M, by + 0.12 * M, (196, 160, 80))
    _cylinder(p, f, (u, v, h1), (u, v, h1 + 0.15), r + 0.15, shade(paint, 0.95), cap=paint, steps=8)
    profile = [(0.0, r + 0.05), (0.4, r * 0.9), (0.8, r * 0.62), (1.1, r * 0.3), (1.25, 0.0)]
    for (za, ra), (zb, rb) in pairwise(profile):
        _cylinder(
            p,
            f,
            (u, v, h1 + 0.15 + za),
            (u, v, h1 + 0.15 + zb),
            max(ra, 0.01),
            TOOL_LEAD,
            r1=max(rb, 0.01),
            steps=10,
            gloss=0.1,
        )
    tip = h1 + 1.4
    x, y = f.at(u, v, tip + 0.12)
    p.ellipse(x - 0.13 * M, y - 0.13 * M, x + 0.13 * M, y + 0.13 * M, TOOL_LEAD)
    _rod3(p, f, (u, v, tip + 0.2), (u, v, tip + 1.3), 0.05, TOOL_IRON)
    _rod3(p, f, (u - 0.35, v + 0.35, tip + 1.1), (u + 0.35, v - 0.35, tip + 1.1), 0.04, TOOL_IRON)
    _rod3(p, f, (u - 0.1, v - 0.5, tip + 1.0), (u + 0.6, v - 0.05, tip + 1.0), 0.18, TOOL_IRON)


def _tool_tunnel(p: Painter, face: Face, s0: float, s1: float, deep: float) -> Callable[[], None]:
    """What shows through a carriage arch into the yard `deep` behind it: the setts of its floor
    going back from the gloom under the arch into the daylight of the yard."""

    def inside() -> None:
        a = face.at
        steps = 8
        w0, w1 = s0 - deep - 1, s1 + deep + 1
        for k in range(steps):
            d0, d1 = deep * k / steps, deep * (k + 1) / steps
            tone = 0.32 + 0.6 * (k / (steps - 1)) ** 1.8
            p.polygon(
                [a(w0, 0, -d0), a(w1, 0, -d0), a(w1, 0, -d1), a(w0, 0, -d1)],
                shade((150, 144, 132), tone),
            )
        for d in np.arange(0.3, deep, 0.4):
            tone = 0.26 + 0.5 * (d / deep) ** 1.8
            _bar(p, a(w0, 0, -d), a(w1, 0, -d), 0.03 * M, shade((150, 144, 132), tone))

    return inside


def _tool_office(
    p: Painter, f: Frame, rng: random.Random, ground: tuple[float, float, float, float]
) -> None:
    """The grand office front of the works: three storeys of soot-dark brick dressed in Sheffield
    sandstone over a ground floor of rusticated stone, its middle bay standing forward all of stone
    under a pediment with a round window, a carriage arch through it into the yard with a Venetian
    window over it, tall sashes under cornices and pediments, a stone cornice and parapet along
    its top, a hipped slate roof with stone stacks and the bell cupola over the middle."""
    u0, u1, v0, v1 = ground
    long, deep = u1 - u0, v1 - v0
    eaves, ground_floor, first, second = 11.0, 4.8, 5.4, 8.6
    lit, side = _hall(p, f, ground, 0, eaves, TOOL_BRICK)
    mid = long / 2
    c0, c1 = mid - 3.6, mid + 3.6
    for face, length in ((lit, long), (side, deep)):
        _brickwork(p, Wall(face, length, eaves), ground_floor, eaves, TOOL_BRICK, rng)
        _tool_soot(p, face, 0, length, ground_floor + 1, eaves, 0.3)
        _tool_ashlar(p, face, 0, length, 0, ground_floor, rng, 0.48, 0.07)
        _ledge(p, face, 0, length, ground_floor, 0.16, 0.24, TOOL_ASHLAR)
        for s in (0.0, length - 0.7):
            z, n = ground_floor, 0
            while z + 0.44 <= eaves - 0.6:
                w = 0.7 if n % 2 == 0 else 0.45
                a = s if s == 0.0 else length - w
                _pane(p, face, a, a + w, z + 0.03, z + 0.42, TOOL_ASHLAR)
                z, n = z + 0.46, n + 1
    bays = [1.7, 4.4, 7.1, 9.8]
    bays += [long - b for b in bays]
    for s in bays:
        _tool_sash(p, lit, s, 1.0, 3.6, 1.2, "key", round_top=True)
        _tool_sash(
            p, lit, s, first, first + 2.5, 1.2, "pediment" if bays.index(s) % 2 else "cornice"
        )
        _tool_sash(p, lit, s, second, second + 1.8, 1.1, "key")
    for s in (1.8, 4.5, 7.2):
        _tool_sash(p, side, s, 1.0, 3.6, 1.1, "key", round_top=True)
        _tool_sash(p, side, s, first, first + 2.5, 1.1, "cornice")
        _tool_sash(p, side, s, second, second + 1.8, 1.0, "key")
    door = bays[1] + 1.35
    _flat_on(p, lit, _arched(door - 0.75, door + 0.75, 0, 2.6, 0.75), TOOL_ASHLAR, 0.02)
    _flat_on(p, lit, _arched(door - 0.55, door + 0.55, 0.3, 2.6, 0.55), (44, 58, 50), 0.03)
    _pane(p, lit, door - 0.04, door + 0.04, 0.3, 3.0, (30, 40, 34), 0.04)
    for k in range(3):
        _hall(
            p,
            f,
            (u0 + door - 1.0 - 0.15 * k, u0 + door + 1.0 + 0.15 * k, v0 - 0.4 - 0.35 * k, v0),
            0,
            0.3 - 0.1 * k,
            TOOL_ASHLAR,
            shade(TOOL_ASHLAR, 1.06),
        )
    centre = (u0 + c0, u0 + c1, v0 - 0.7, v0)
    clit, cside = _hall(p, f, centre, 0, eaves, TOOL_ASHLAR)
    cw = c1 - c0
    _tool_ashlar(p, clit, 0, cw, 0, ground_floor, rng, 0.48, 0.07)
    _tool_ashlar(p, clit, 0, cw, ground_floor, eaves, rng)
    _tool_ashlar(p, cside, 0, 0.7, 0, eaves, rng)
    _ledge(p, clit, 0, cw, ground_floor, 0.16, 0.24, TOOL_ASHLAR)
    _ledge(p, cside, 0, 0.7, ground_floor, 0.16, 0.24, TOOL_ASHLAR)
    for s in (0.35, cw - 0.35):
        _pane(
            p,
            clit,
            s - 0.35,
            s + 0.35,
            ground_floor + 0.2,
            eaves - 0.8,
            TOOL_ASHLAR,
            o=0.12,
            k=1.05,
        )
        _shadow(p, clit, s + 0.35, s + 0.6, ground_floor + 0.2, eaves - 0.8, 0.12)
    arch = _arched(cw / 2 - 1.8, cw / 2 + 1.8, 0, 2.9, 1.8)
    _flat_on(p, clit, _arched(cw / 2 - 2.15, cw / 2 + 2.15, 0, 2.9, 2.15), shade(TOOL_ASHLAR, 0.9))
    _flat_on(p, clit, arch, TOOL_GLOOM)
    with _seen_through(p, _on_face(clit, arch)):
        _tool_tunnel(p, clit, cw / 2 - 1.8, cw / 2 + 1.8, deep + 0.7)()
        _shadow(p, clit, cw / 2 - 1.8, cw / 2 + 1.8, 2.0, 4.8, 0.4)
    _pane(p, clit, cw / 2 - 0.22, cw / 2 + 0.22, 4.4, 5.0, TOOL_ASHLAR, o=0.04, k=1.08)
    for sgn in (-1, 1):
        s = cw / 2 + sgn * 1.7
        _rod(p, clit, (s - 0.2 * sgn, 0.05), (s - 0.2 * sgn, 2.7), 0.06, TOOL_IRON, 0.2)
    _tool_sash(p, clit, cw / 2, first, first + 2.7, 1.3, "key", round_top=True)
    for sgn in (-1, 1):
        _tool_sash(p, clit, cw / 2 + sgn * 1.25, first, first + 2.0, 0.7, "flat")
    _ledge(p, clit, cw / 2 - 2.0, cw / 2 + 2.0, first, 0.2, 0.18, TOOL_ASHLAR)
    for s in (cw / 2 - 1.6, cw / 2, cw / 2 + 1.6):
        _tool_sash(p, clit, s, second, second + 1.8, 1.0, "key")
    for face, a, b in ((lit, 0, long), (side, 0, deep), (clit, 0, cw), (cside, 0, 0.7)):
        _pane(p, face, a, b, eaves - 0.7, eaves - 0.25, TOOL_ASHLAR, k=0.94)
        _ledge(p, face, a - 0.1, b + 0.1, eaves, 0.4, 0.3, TOOL_ASHLAR)
        _shadow(p, face, a, b, eaves - 0.9, eaves - 0.3, 0.2)
    _tool_hipped(p, f, rng, ground, eaves + 0.5, 3.4, 0.5)
    for su, sv in ((u0 + 3.0, v0 + 4.5), (u1 - 3.0, v0 + 4.5)):
        _tool_stone_stack(p, f, su, sv, eaves + 2.0, eaves + 4.6)
    for face, length, base in ((lit, long, Face(f, u0, v0, True)), (side, deep, side)):
        _hall(
            p,
            f,
            (u0, u1, v0, v0 + 0.3) if face is lit else (u1 - 0.3, u1, v0, v1),
            eaves,
            eaves + 0.9,
            TOOL_ASHLAR,
            shade(TOOL_ASHLAR, 1.06),
        )
        _ledge(p, base, -0.05, length + 0.05, eaves + 1.0, 0.12, 0.14, TOOL_ASHLAR)
    pu0, pu1 = u0 + c0 - 0.1, u0 + c1 + 0.1
    pv = v0 - 0.7
    apex = eaves + 3.0
    pf = Face(f, pu0, pv, True)
    w = pu1 - pu0
    _face(
        p,
        f,
        [
            (pu0, pv, eaves + 0.1),
            (pu0, pv + 6.0, eaves + 0.1),
            (pu0 + w / 2, pv + 6.0, apex),
            (pu0 + w / 2, pv, apex),
        ],
        TOOL_SLATE,
        0.7,
    )
    _face(
        p,
        f,
        [
            (pu1, pv, eaves + 0.1),
            (pu1, pv + 6.0, eaves + 0.1),
            (pu1 - w / 2, pv + 6.0, apex),
            (pu1 - w / 2, pv, apex),
        ],
        TOOL_SLATE,
        0.7,
    )
    p.polygon([pf.at(0, eaves), pf.at(w, eaves), pf.at(w / 2, apex)], pf.tone(TOOL_ASHLAR))
    p.polygon(
        [pf.at(0.6, eaves + 0.35), pf.at(w - 0.6, eaves + 0.35), pf.at(w / 2, apex - 0.45)],
        pf.tone(TOOL_ASHLAR, 0.9),
    )
    for a, b in (((0, eaves), (w / 2, apex)), ((w / 2, apex), (w, eaves))):
        _bar(p, pf.at(*a), pf.at(*b), 0.35 * M, pf.tone(TOOL_ASHLAR, 1.08))
    ox, oy = pf.at(w / 2, eaves + 1.2)
    q = 0.6 * M
    p.ellipse(ox - q * 1.3, oy - q * 1.3, ox + q * 1.3, oy + q * 1.3, pf.tone(TOOL_ASHLAR, 1.06))
    p.ellipse(ox - q, oy - q, ox + q, oy + q, TOOL_GLASS)
    _bar(p, (ox - q, oy), (ox + q, oy), 0.05 * M, (230, 226, 214))
    _bar(p, (ox, oy - q), (ox, oy + q), 0.05 * M, (230, 226, 214))
    _tool_cupola(p, f, u0 + mid, v0 + deep / 2, eaves + 3.6)


# The tilt-hammer shed ------------------------------------------------------------------------------
def _tool_tilt_hammer(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """A tilt hammer at work: a cast-iron anvil block on its stone bed at (u, v), the hammer head
    on the end of a great oak helve running back along v to its pivot in an iron hurst frame and
    the cam ring that lifts it, a white-hot bar drawn out on the anvil and the sparks flying."""
    at = _straight(0, 0)
    oak = (104, 78, 54)
    _block(
        p,
        f,
        at,
        (u - 0.6, u + 0.6),
        (-v - 0.6, -v + 0.6),
        (0, 0.3),
        (130, 124, 114),
        shade((130, 124, 114), 1.06),
        0.72,
    )
    _block(
        p,
        f,
        at,
        (u - 0.32, u + 0.32),
        (-v - 0.32, -v + 0.32),
        (0.3, 0.75),
        TOOL_IRON,
        (70, 70, 76),
        0.72,
    )
    tail = v + 3.6
    _cylinder(
        p,
        f,
        (u - 0.25, tail + 0.6, 0.95),
        (u + 0.25, tail + 0.6, 0.95),
        0.9,
        (54, 54, 58),
        cap=(66, 66, 70),
        steps=16,
    )
    for t in np.linspace(0, 2 * math.pi, 7)[:-1]:
        cu, cz = tail + 0.6 + 0.95 * math.cos(t), 0.95 + 0.95 * math.sin(t)
        _block(
            p,
            f,
            at,
            (u + 0.2, u + 0.3),
            (-cu - 0.1, -cu + 0.1),
            (cz - 0.1, cz + 0.1),
            (84, 84, 90),
            None,
            0.7,
        )
    for du in (-0.55, 0.42):
        _block(
            p,
            f,
            at,
            (u + du, u + du + 0.18),
            (-(v + 2.7) - 0.2, -(v + 2.7) + 0.2),
            (0, 1.9),
            oak,
            shade(oak, 1.1),
            0.72,
        )
    _block(
        p,
        f,
        at,
        (u - 0.17, u + 0.17),
        (-(tail + 0.15), -(v + 0.1)),
        (1.15, 1.5),
        oak,
        shade(oak, 1.12),
        0.72,
    )
    for vv in (v + 0.7, v + 2.7, tail - 0.3):
        _block(
            p,
            f,
            at,
            (u - 0.2, u + 0.2),
            (-vv - 0.08, -vv + 0.08),
            (1.12, 1.53),
            (70, 70, 76),
            None,
            0.7,
        )
    _block(
        p,
        f,
        at,
        (u - 0.62, u + 0.62),
        (-(v + 2.7) - 0.1, -(v + 2.7) + 0.1),
        (1.6, 1.8),
        TOOL_IRON,
        None,
        0.7,
    )
    _block(
        p,
        f,
        at,
        (u - 0.28, u + 0.28),
        (-v - 0.3, -v + 0.3),
        (0.95, 1.6),
        TOOL_IRON,
        (74, 74, 80),
        0.72,
    )
    _rod3(p, f, (u + 0.05, v - 1.7, 0.84), (u + 0.05, v + 0.15, 0.84), 0.16, TOOL_HOT)
    _rod3(p, f, (u + 0.05, v - 1.7, 0.84), (u + 0.05, v - 0.9, 0.84), 0.12, (214, 112, 56))
    x, y = f.at(u, v - 0.1, 0.8)
    p.soft([(x - 1.2 * M, y - 0.9 * M, x + 1.2 * M, y + 0.6 * M)], TOOL_GLOW, 0.45, 0.35)
    _tool_sparks(p, (x, y), math.pi * 0.25, 18, rng, 1.4)
    _tool_sparks(p, (x, y), math.pi * 0.75, 10, rng, 1.0)


def _tool_hammer_shed(
    p: Painter,
    f: Frame,
    rng: random.Random,
    ground: tuple[float, float, float, float],
    hammers: int = 1,
) -> None:
    """The tilt-hammer shed: a long brick shed open along its shaded side on timber posts, its
    floor of cinders, a tilt hammer drawing out a white-hot bar just inside with the tilter
    holding it, a reheating furnace glowing at its far end with a smith at it and new pick heads
    cooling at the near end; its lit gable closed in brick with a round window, under a slate
    roof with a louvre."""
    u0, u1, v0, v1 = ground
    eaves = 5.0
    lay_ground(
        p, f, [(u0, v0), (u1 + 0.8, v0), (u1 + 0.8, v1), (u0, v1)], "cinders", fray=0.4, seed=21
    )
    back = Face(f, u0, v0, False)
    p.polygon(
        [back.at(0, 0), back.at(v1 - v0, 0), back.at(v1 - v0, eaves), back.at(0, eaves)],
        (58, 42, 38),
    )
    end = Face(f, u0, v1, True)
    p.polygon(
        [end.at(0, 0), end.at(u1 - u0, 0), end.at(u1 - u0, eaves), end.at(0, eaves)], (80, 56, 46)
    )
    at = _straight(0, 0)
    fu0, fu1, fv0, fv1 = u1 - 3.2, u1 - 0.9, v1 - 2.6, v1 - 0.2
    _block(p, f, at, (fu0, fu1), (-fv1, -fv0), (0, 1.9), (100, 58, 46), (116, 66, 50), 0.72)
    door = Face(f, fu1, fv0, False)
    x, y = door.at(1.2, 0.8)
    p.soft([(x - 2.0 * M, y - 1.6 * M, x + 2.0 * M, y + 1.2 * M)], TOOL_GLOW, 0.55, 0.5)
    _pane(p, door, 0.6, 1.8, 0.35, 1.25, TOOL_HOT, o=0.01)
    _pane(p, door, 0.85, 1.55, 0.45, 1.0, (255, 250, 220), o=0.02)
    _tool_person(p, f, u1 - 0.3, fv0 - 0.6, arm="down")
    for k in reversed(range(hammers)):
        _tool_tilt_hammer(p, f, u1 - 1.5, v0 + 4.0 + 6.4 * k, rng)
        _tool_person(p, f, u1 - 1.0, v0 + 1.9 + 6.4 * k, arm="down")
    for k in range(3):
        _tool_picks(p, f, u0 + 1.0 + 0.8 * k, v0 + 0.9, 0.0, 6, "v")
    gable = Face(f, u0, v0, True)
    wide = u1 - u0
    p.polygon(
        [gable.at(0, 0), gable.at(wide, 0), gable.at(wide, eaves), gable.at(0, eaves)], TOOL_BRICK
    )
    _brickwork(p, Wall(gable, wide, eaves), 0.5, eaves, TOOL_BRICK, rng)
    _pane(p, gable, 0, wide, 0, 0.5, shade(TOOL_BRICK, 0.7))
    _tool_soot(p, gable, 0, wide, 1.5, eaves, 0.4)
    _tool_window(p, gable, 2.2, 1.2, 3.6, 1.5, 3, 4)
    _tool_window(p, gable, wide - 2.4, 1.2, 3.6, 1.5, 3, 4, glow=0.45)
    _hall(p, f, (u1 - 0.5, u1, v0, v0 + 0.6), 0, eaves, TOOL_BRICK)
    for vv in np.arange(v0 + 3.0, v1 - 0.5, 3.0):
        _hall(p, f, (u1 - 0.3, u1, vv - 0.15, vv + 0.15), 0, eaves, (96, 74, 54))
        _rod3(
            p,
            f,
            (u1 - 0.1, vv - 0.1, eaves - 0.8),
            (u1 - 0.1, vv - 0.8, eaves - 0.1),
            0.12,
            (96, 74, 54),
        )
        _rod3(
            p,
            f,
            (u1 - 0.1, vv + 0.1, eaves - 0.8),
            (u1 - 0.1, vv + 0.8, eaves - 0.1),
            0.12,
            (96, 74, 54),
        )
    _hall(p, f, (u1 - 0.35, u1 + 0.05, v0, v1), eaves - 0.35, eaves, (90, 70, 52))

    def round_window(face: Face) -> None:
        x, y = face.at(wide / 2, eaves + 1.2)
        q = 0.55 * M
        p.ellipse(x - q * 1.3, y - q * 1.3, x + q * 1.3, y + q * 1.3, face.tone(TOOL_STONE))
        p.ellipse(x - q, y - q, x + q, y + q, TOOL_GLASS)

    _tool_roof_v(p, f, rng, ground, eaves, 2.8, gable=round_window)
    _tool_louvre_v(p, f, (u0 + u1) / 2, v0 + 3.0, v1 - 4.0, eaves + 2.8)
    su, sv = (fu0 + fu1) / 2, (fv0 + fv1) / 2
    _tool_forge_stack(p, f, su, sv, 1.3, eaves + 1.0, eaves + 4.2)
    _tool_smoke(p, f, su, sv, eaves + 4.2, 0.55)


def _tool_louvre_v(
    p: Painter, f: Frame, um: float, v0: float, v1: float, ridge: float, wide: float = 1.3
) -> None:
    """A louvred vent astride a ridge running along v from `v0` to `v1` over (um, ridge)."""
    h = wide / 2
    lit = Face(f, um - h, v0, True)
    side = Face(f, um + h, v0, False)
    _face(
        p,
        f,
        [
            (um - h, v0, ridge - 0.3),
            (um + h, v0, ridge - 0.3),
            (um + h, v0, ridge + 0.7),
            (um - h, v0, ridge + 0.7),
        ],
        (52, 50, 52),
        0.7,
    )
    _face(
        p,
        f,
        [
            (um + h, v0, ridge - 0.3),
            (um + h, v1, ridge - 0.3),
            (um + h, v1, ridge + 0.7),
            (um + h, v0, ridge + 0.7),
        ],
        (52, 50, 52),
        0.7,
    )
    for z in np.arange(ridge - 0.1, ridge + 0.65, 0.16):
        _rod(p, lit, (0.05, z), (wide - 0.05, z), 0.06, (98, 94, 92))
        _rod(p, side, (0.05, z), (v1 - v0 - 0.05, z), 0.06, (80, 76, 74))
    e = 0.2
    l0, top, r0 = (um - h - e, ridge + 0.6), (um, ridge + 1.15), (um + h + e, ridge + 0.6)
    _face(
        p,
        f,
        [
            (l0[0], v0 - e, l0[1]),
            (top[0], v0 - e, top[1]),
            (top[0], v1 + e, top[1]),
            (l0[0], v1 + e, l0[1]),
        ],
        shade(TOOL_SLATE, 0.9),
        0.7,
    )
    _face(
        p,
        f,
        [
            (r0[0], v0 - e, r0[1]),
            (top[0], v0 - e, top[1]),
            (top[0], v1 + e, top[1]),
            (r0[0], v1 + e, r0[1]),
        ],
        shade(TOOL_SLATE, SHADED),
        0.7,
    )
    _face(
        p,
        f,
        [(l0[0], v0 - e, l0[1]), (r0[0], v0 - e, r0[1]), (top[0], v0 - e, top[1])],
        TOOL_SLATE,
        0.7,
    )


def _tool_gent(p: Painter, f: Frame, u: float, v: float) -> None:
    """A master cutler in a black frock coat and top hat."""
    x, y = f.at(u, v)
    m = M
    coat = (34, 32, 36)
    _bar(p, (x - 0.08 * m, y), (x - 0.08 * m, y - 0.85 * m), 0.14 * m, (60, 56, 58))
    _bar(p, (x + 0.08 * m, y), (x + 0.08 * m, y - 0.85 * m), 0.14 * m, (48, 44, 46))
    p.polygon(
        [
            (x - 0.26 * m, y - 0.6 * m),
            (x + 0.26 * m, y - 0.6 * m),
            (x + 0.21 * m, y - 1.46 * m),
            (x - 0.21 * m, y - 1.46 * m),
        ],
        coat,
    )
    p.polygon(
        [(x - 0.05 * m, y - 1.2 * m), (x + 0.05 * m, y - 1.2 * m), (x, y - 1.46 * m)],
        (236, 232, 224),
    )
    p.blob(x - 0.12 * m, y - 1.74 * m, x + 0.12 * m, y - 1.44 * m, TOOL_SKIN)
    p.blob(x - 0.17 * m, y - 1.78 * m, x + 0.17 * m, y - 1.68 * m, coat)
    p.polygon(
        [
            (x - 0.11 * m, y - 1.72 * m),
            (x + 0.11 * m, y - 1.72 * m),
            (x + 0.11 * m, y - 2.05 * m),
            (x - 0.11 * m, y - 2.05 * m),
        ],
        coat,
    )


# The mega works ---------------------------------------------------------------------------------
# The corners of a cell's hexagon on the ground in metres from its middle, as the painter has
# them (0, -T), (H, -T/2), (H, T/2), (0, T), (-H, T/2) and (-H, -T/2): back, right back, right
# front, front, left front and left back.
TOOL_HEX_H = 32.6
TOOL_HEX_T = TOOL_HEX_H * 0.577


def _tool_hex(inset: float = 0.0) -> list[tuple[float, float]]:
    """The corners of the cell's hexagon on the ground in metres from its middle, `inset` metres
    in from its edges, edges parallel to the cell's."""
    h, t = TOOL_HEX_H / M, TOOL_HEX_T / M
    apothem = h / math.sqrt(2)
    k = (apothem - inset) / apothem
    out = []
    for x, y in ((0, -t), (h, -t / 2), (h, t / 2), (0, t), (-h, t / 2), (-h, -t / 2)):
        out.append(((x + 2 * y) / 2 * k, (x - 2 * y) / 2 * k))
    return out


def _tool_along(a: tuple[float, float], b: tuple[float, float], t: float) -> tuple[float, float]:
    return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t


def _tool_vulcan(p: Painter, f: Frame, u: float, v: float, z: float) -> None:
    """A bronze Vulcan standing on a pedestal over the pediment of the works, his hammer raised
    over his anvil: the god of the forge for the works' sign."""
    bronze = (92, 86, 66)
    at = _straight(0, 0)
    _block(
        p,
        f,
        at,
        (u - 0.45, u + 0.45),
        (-v - 0.45, -v + 0.45),
        (z, z + 0.7),
        TOOL_ASHLAR,
        shade(TOOL_ASHLAR, 1.06),
        0.75,
    )
    x, y = f.at(u, v, z + 0.7)
    m = M
    p.polygon(
        [
            (x - 0.3 * m, y),
            (x + 0.3 * m, y),
            (x + 0.24 * m, y - 0.32 * m),
            (x - 0.24 * m, y - 0.32 * m),
        ],
        shade(bronze, 0.8),
    )
    _bar(p, (x - 0.12 * m, y - 0.3 * m), (x - 0.1 * m, y - 1.1 * m), 0.18 * m, shade(bronze, 0.9))
    _bar(p, (x + 0.12 * m, y - 0.3 * m), (x + 0.16 * m, y - 1.1 * m), 0.18 * m, shade(bronze, 0.75))
    p.polygon(
        [
            (x - 0.27 * m, y - 1.05 * m),
            (x + 0.27 * m, y - 1.05 * m),
            (x + 0.24 * m, y - 1.85 * m),
            (x - 0.24 * m, y - 1.85 * m),
        ],
        bronze,
    )
    p.polygon(
        [
            (x + 0.02 * m, y - 1.05 * m),
            (x + 0.27 * m, y - 1.05 * m),
            (x + 0.24 * m, y - 1.85 * m),
            (x + 0.02 * m, y - 1.85 * m),
        ],
        shade(bronze, 0.78),
    )
    p.blob(x - 0.14 * m, y - 2.18 * m, x + 0.14 * m, y - 1.84 * m, shade(bronze, 1.08))
    _bar(p, (x - 0.24 * m, y - 1.8 * m), (x - 0.34 * m, y - 1.2 * m), 0.12 * m, bronze)
    _bar(
        p, (x + 0.22 * m, y - 1.8 * m), (x + 0.46 * m, y - 2.35 * m), 0.12 * m, shade(bronze, 0.85)
    )
    _bar(p, (x + 0.46 * m, y - 2.35 * m), (x + 0.3 * m, y - 2.75 * m), 0.06 * m, shade(bronze, 0.7))
    _bar(
        p, (x + 0.16 * m, y - 2.72 * m), (x + 0.46 * m, y - 2.86 * m), 0.16 * m, shade(bronze, 0.7)
    )
    p.glaze(
        [
            (x - 0.24 * m, y - 1.85 * m),
            (x - 0.1 * m, y - 1.85 * m),
            (x - 0.12 * m, y - 1.1 * m),
            (x - 0.27 * m, y - 1.1 * m),
        ],
        (150, 140, 110),
        0.25,
    )


def _tool_crane(p: Painter, f: Frame, u: float, v: float) -> None:
    """A timber derrick crane in the yard: a mast on crossed sleepers held by its back stays, its
    jib swung out towards the front with a bundle of steel bars hanging from its chain, and the
    hand winch at its foot."""
    wood = (126, 102, 76)
    mast = (u, v, 6.4)
    for a, b in (((u - 1.6, v, 0.1), (u + 1.6, v, 0.1)), ((u, v - 1.6, 0.1), (u, v + 1.6, 0.1))):
        _rod3(p, f, a, b, 0.22, shade(wood, 0.85))
    for su, sv in ((-2.2, 2.6), (2.4, 2.2)):
        _rod3(p, f, (u + su, v + sv, 0.0), mast, 0.06, (70, 64, 58))
    _rod3(p, f, (u, v, 0.0), mast, 0.26, wood)
    tip = (u + 2.6, v - 2.4, 5.4)
    _rod3(p, f, (u + 0.15, v - 0.15, 1.0), tip, 0.2, shade(wood, 1.08))
    _rod3(p, f, mast, tip, 0.05, (70, 64, 58))
    hook = (tip[0], tip[1], 2.2)
    _rod3(p, f, tip, hook, 0.04, (54, 52, 50))
    for k in range(5):
        dz = 0.07 * (k % 2)
        _rod3(
            p,
            f,
            (hook[0] - 1.3, hook[1] + 0.06 * k, 2.0 + dz),
            (hook[0] + 1.3, hook[1] + 0.06 * k, 2.0 + dz),
            0.08,
            shade(TOOL_BAR, 0.95 + 0.05 * k),
        )
    for d in (-0.9, 0.9):
        _rod3(p, f, hook, (hook[0] + d, hook[1] + 0.12, 2.1), 0.03, (54, 52, 50))
    _block(
        p,
        f,
        _straight(0, 0),
        (u + 0.3, u + 0.9),
        (-v - 0.3, -v + 0.3),
        (0.2, 0.9),
        (70, 70, 76),
        None,
        0.7,
    )
    x, y = f.at(u + 0.6, v - 0.3, 0.55)
    p.ellipse(x - 0.3 * M, y - 0.3 * M, x + 0.3 * M, y + 0.3 * M, (84, 84, 90))


def mega_tool_works() -> Sprite:
    """A great Sheffield steel and tool works filling its whole cell: a grand office front of three
    storeys in soot-dark brick and sandstone, its pedimented middle bay crowned with a bronze
    Vulcan raising his hammer, a carriage arch into the yard and a bell cupola over it, a paved
    walk and railings along the cell's edge, a master cutler at his door and carts turning in;
    behind it a cobbled courtyard with crucibles drying, coke and steel bars; at its back the long
    crucible melting shop with its row of twelve short square stacks shimmering with heat; on the
    left the four-storey warehouse of the little mesters with lights in its roof; and on the right
    the tilt-hammer shed open along its length, two great hammers beating out white-hot bars in
    showers of sparks, with the grinding hull behind it, a boundary wall round the yard along the
    cell's edges."""
    rng = random.Random(1851)
    p, f = _tool_canvas(0.0, 0.0, 37, 36, 25)
    _, right_back, right_front, front, left_front, _ = _tool_hex(2.6)
    office = (-14.0, 18.0, -21.0, -12.0)
    melt = (-18.0, 19.0, 16.0, 23.0)
    wing = (-24.0, -16.0, -11.0, 14.0)
    hull = (15.5, 23.0, 8.0, 14.6)
    shed = (15.0, 24.0, -10.0, 6.0)
    lay_ground(
        p,
        f,
        [(-16.0, -12.0), (15.0, -12.0), (15.0, 16.0), (-16.0, 16.0)],
        "setts",
        fray=0.3,
        seed=31,
    )
    lay_ground(
        p,
        f,
        [(-14.6, -21.0), (18.6, -21.0), (18.6, -24.4), (-14.6, -24.4)],
        "flagstones",
        kerb=True,
        seed=32,
    )
    lay_ground(
        p,
        f,
        [
            (-1.2, -24.0),
            (5.4, -24.0),
            _tool_along(front, left_front, 0.42),
            _tool_along(front, left_front, 0.62),
        ],
        "setts",
        seed=33,
    )
    lay_ground(
        p,
        f,
        [
            (18.0, -12.0),
            (24.0, -12.0),
            (24.8, 7.0),
            _tool_along(right_front, right_back, 0.25),
            _tool_along(right_front, front, 0.6),
            (18.6, -21.5),
        ],
        "cinders",
        seed=34,
    )
    lay_ground(
        p,
        f,
        [
            (22.0, 6.0),
            (24.5, 7.5),
            _tool_along(right_front, right_back, 0.7),
            (25.0, 16.0),
            (23.0, 15.2),
        ],
        "earth",
        seed=35,
    )
    stacks = list(np.arange(-16.0, 18.0, 3.0))
    for k, u in enumerate(stacks):
        _tool_crucible_stack(p, f, u, 22.3, 5.4, 12.6 + 0.25 * (k % 3 == 1), rng)
    for k, u in enumerate(stacks):
        if k % 3 != 2:
            _tool_haze(p, f, u, 22.3, 12.8, rng)
    lit, side = _tool_walls(p, f, rng, melt, 5.8)
    for s in np.arange(9.0, 36.0, 3.0):
        if abs(s - 21.0) > 1.6:
            _tool_window(p, lit, s, 1.2, 4.8, 1.6, 3, 5, glow=0.35 if int(s) % 4 == 0 else 0.0)
    _tool_doorway(p, f, lit, 21.0, 2.6, 3.5, _tool_melting_floor(p, lit, 19.7, 22.3, rng), leaf=1)
    _tool_spill(p, lit, 19.7, 22.3, 2.4)
    _tool_doorway(p, f, lit, 4.0, 2.4, 3.3, _tool_melting_floor(p, lit, 2.8, 5.2, rng), leaf=-1)
    _tool_spill(p, lit, 2.8, 5.2, 2.2)
    _tool_window(p, side, 2.2, 1.2, 4.8, 1.5, 3, 5)
    _tool_window(p, side, 4.8, 1.2, 4.8, 1.5, 3, 5)
    _tool_roof_u(p, f, rng, melt, 5.8, 2.6)
    _tool_louvre(p, f, -10.0, 15.0, 19.5, 8.4, 1.2)
    _tool_pots(p, f, -9.0, 13.6, 2, 7)
    _tool_pots(p, f, 6.5, 13.6, 2, 6)
    _tool_heap(p, f, 12.4, 13.4, 1.3, 1.0, TOOL_COKE, rng)
    _tool_heap(p, f, -13.0, 13.2, 1.1, 0.8, TOOL_COKE, rng)
    _tool_person(p, f, 3.2, 13.0, arm="down")
    _tool_person(p, f, 0.0, 12.6, apron=None, shirt=(160, 148, 124), arm="shoulder")
    _tool_trestle_bars(p, f, -6.0, 8.0, 3.2, 3, 6)
    _tool_trestle_bars(p, f, -1.4, 8.0, 3.2, 2, 6)
    _tool_crane(p, f, -2.6, 4.6)
    _tool_person(p, f, -1.6, 4.0, arm="down")
    _tool_person(p, f, 1.2, 2.4, apron=None, shirt=(170, 160, 136), arm="down")
    _tool_person(p, f, -9.0, 10.6, arm="shoulder")
    _tool_crate(p, f, -14.0, 5.0, "s")
    _tool_crate(p, f, -14.0, 3.6, "c")
    _tool_crate(p, f, -12.6, 5.0, "s")
    _tool_stone_pile(p, f, 11.0, 6.0, 4)
    _tool_stone_pile(p, f, 12.8, 7.6, 2)
    _tool_person(p, f, 5.0, 6.4, arm="hammer")
    _tool_trough(p, f, 4.0, 4.6)

    def load(u: float, v: float, z: float) -> None:
        for k in range(3):
            _tool_crate(p, f, u + 0.2 + 1.0 * k, v + 0.1, "s" if k != 1 else "c")

    _tool_cart(p, f, -12.4, 0.6, load)
    _tool_person(p, f, -13.6, 2.4, apron=None, shirt=(130, 120, 104), arm="down")
    lit, side = _tool_walls(p, f, rng, wing, 13.4)
    for z0 in (0.9, 4.4, 7.8):
        for s in np.arange(1.6, 25.0, 2.8):
            glow = 0.4 if z0 < 1 and int(s) % 2 == 0 else 0.0
            _tool_window(p, side, s, z0, z0 + 2.0, 1.4, 3, 4, glow=glow)
    for z in (3.6, 7.2, 10.4):
        _ledge(p, side, 0, 25.0, z, 0.1, 0.18, TOOL_STONE)
    _tool_long_window(p, side, 0.8, 24.2, 11.0, 12.9, 10)
    for z0 in (0.9, 4.4, 7.8):
        _tool_window(p, lit, 2.0, z0, z0 + 2.0, 1.3, 3, 3)
        _tool_window(p, lit, 6.0, z0, z0 + 2.0, 1.3, 3, 3)
    _tool_long_window(p, lit, 0.8, 7.2, 11.0, 12.9, 3)

    def wing_gable(face: Face) -> None:
        _tool_taking_in(p, face, 4.0, 13.6, 15.2, 1.1)

    _, right = _tool_roof_v(p, f, rng, wing, 13.4, 3.2, gable=wing_gable)
    _tool_rooflights(p, f, right, [3.0, 7.5, 12.0, 16.5, 21.0], 1.2, 1.0, 2.8)
    _tool_iron_flue(p, f, 21.6, 13.6, 4.0, 13.0, 0.32)
    _tool_smoke(p, f, 21.6, 13.6, 13.3, 0.5, 2)
    lit, side = _tool_walls(p, f, rng, hull, 4.2)
    for s in (1.6, 4.6):
        _tool_window(p, side, s, 1.0, 3.3, 2.0, 4, 3)
    _tool_roof_v(p, f, rng, hull, 4.2, 2.2)
    _tool_leant_stones(p, f, side, 1.4, 2)
    _tool_leant_stones(p, f, side, 4.4, 1)
    _tool_stone_pile(p, f, 25.6, 12.0, 3)
    _tool_hammer_shed(p, f, rng, shed, hammers=2)
    _tool_trestle_bars(p, f, 19.4, -12.8, 3.0, 3, 6)
    _tool_office(p, f, rng, office)
    _tool_vulcan(p, f, office[0] + (office[1] - office[0]) / 2, office[2] - 0.35, 14.0)
    for u, v in ((-3.0, -23.6), (8.0, -23.6)):
        _tool_lamp(p, f, u, v)

    def bars(u: float, v: float, z: float) -> None:
        _tool_bars(p, f, u, v + 0.1, z, 2.7, 3, 6)

    _tool_gent(p, f, -7.6, -22.4)
    _tool_person(p, f, -6.2, -23.0, apron=None, shirt=(140, 132, 118), arm="down")
    _tool_cart(p, f, -1.6, -25.4, bars)
    _tool_person(p, f, 12.0, -22.8, arm="shoulder")

    def more_bars(u: float, v: float, z: float) -> None:
        _tool_bars(p, f, u, v + 0.1, z, 2.7, 2, 6)
        _tool_handles(p, f, u + 0.2, v + 0.95, z, 2.3, 6)

    _tool_cart(p, f, 18.8, -17.2, more_bars)
    _tool_person(p, f, 21.0, -14.6, arm="down")
    return _tool_done(p)
