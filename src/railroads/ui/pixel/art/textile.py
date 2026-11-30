"""Textile mills, small, big and mega, built like models on a layout and measured in metres by the
house (parts.METRE): Pennine mills of honey gritstone gone dark with soot, rows of tall
small-paned windows, slate roofs, an engine house with tall round-headed windows, a chimney of
their own, and weaving sheds under north-light sawtooth roofs of slate and glass. The tell is the
cloth: lengths dyed in indigo, madder and weld stretched on tenter frames on the grass to dry,
and bolts of it on the carts.

The small mill is a Pennine cotton mill of about 1800 with a stair tower and an octagonal
chimney; the big one a Lancashire mill of the 1860s, five storeys with a water tower under a
pavilion roof and an ornate chimney; the mega one a palace of industry like Saltaire, an
Italianate mill of six storeys with twin belvedere towers over its door and a campanile for a
chimney, behind long ranges of weaving sheds."""

import math
import random
from itertools import pairwise

import numpy as np

from railroads.ui.pixel.art import grounds
from railroads.ui.pixel.art.arms_and_rails import (
    _arched,
    _block,
    _cylinder,
    _face,
    _flat_on,
    _rod3,
    _straight,
)
from railroads.ui.pixel.art.homes import (
    Face,
    Frame,
    Slope,
    Wall,
    _caps,
    _hall,
    _ledge,
    _pane,
    _rod,
    _roof_plane,
    _shadow,
)
from railroads.ui.pixel.art.luxury_houses import _lux_horse, _lux_wheel
from railroads.ui.pixel.art.painter import RGB, Painter, Sprite, shade
from railroads.ui.pixel.art.parts import BEAST, METRE, _bar

type Ground = tuple[float, float, float, float]

M = METRE

TEXTILE_STONE: RGB = (200, 174, 128)
TEXTILE_DRESSING: RGB = (224, 208, 170)
TEXTILE_SOOT: RGB = (52, 44, 38)
TEXTILE_SLATE: RGB = (74, 80, 94)
TEXTILE_LEAD: RGB = (112, 118, 124)
TEXTILE_GLASS: RGB = (50, 60, 76)
TEXTILE_FRAME: RGB = (236, 232, 220)
TEXTILE_SKYLIGHT: RGB = (176, 200, 214)
TEXTILE_ROOF_GLASS: RGB = (138, 164, 186)
TEXTILE_GREEN: RGB = (46, 76, 60)
TEXTILE_IRON: RGB = (40, 40, 44)
TEXTILE_GILT: RGB = (214, 176, 84)
TEXTILE_TIMBER: RGB = (120, 92, 64)
TEXTILE_POST: RGB = (112, 96, 78)
TEXTILE_INDIGO: RGB = (52, 64, 116)
TEXTILE_MADDER: RGB = (164, 62, 50)
TEXTILE_WELD: RGB = (204, 174, 76)
TEXTILE_CALICO: RGB = (236, 228, 206)
TEXTILE_GREEN_DYE: RGB = (78, 106, 74)
TEXTILE_PUCE: RGB = (118, 70, 62)
TEXTILE_COTTON: RGB = (240, 236, 226)
TEXTILE_JUTE: RGB = (164, 134, 92)
TEXTILE_SMOKE: RGB = (206, 204, 204)
TEXTILE_SKIN: RGB = (232, 190, 160)
TEXTILE_DARK: RGB = (34, 30, 30)

# What the hands wear: a skirt or coat and a shawl.
TEXTILE_CLOTHES: tuple[tuple[RGB, RGB], ...] = (
    ((60, 58, 70), (120, 104, 92)),
    ((54, 60, 74), (150, 140, 120)),
    ((70, 54, 52), (96, 110, 120)),
    ((58, 64, 58), (140, 96, 84)),
)


def _textile_frame(
    width: float, height: float, anchor: tuple[float, float], centre: tuple[float, float]
) -> tuple[Painter, Frame]:
    """A painter `width` by `height` units and a frame of metres whose ground point `centre`
    (u, v) stands on the painter's anchor."""
    u, v = centre
    return Painter(width, height, anchor), Frame(-(u + v) * M, -(u - v) * M / 2)


def _textile_ashlar(
    p: Painter, wall: Wall, z0: float, z1: float, rng: random.Random, stone: RGB = TEXTILE_STONE
) -> None:
    """Courses of dressed gritstone over a wall from `z0` up to `z1`, each block its own shade,
    the joints showing between them."""
    course, z, row = 0.36, z0, 0
    while z < z1 - 0.06:
        top = min(z + course, z1)
        lo, hi = wall.extent(top)
        s = lo - (0.45 if row % 2 else 0.0) - rng.uniform(0, 0.25)
        while s < hi:
            long = rng.uniform(0.7, 1.25)
            a, b = max(s, lo) + 0.04, min(s + long, hi) - 0.04
            if b - a > 0.12:
                tint = shade(stone, rng.uniform(0.9, 1.1))
                _pane(p, wall.face, a, b, z + 0.045, top - 0.02, tint)
            s += long
        z, row = top, row + 1


def _textile_soot(p: Painter, wall: Wall, z0: float, z1: float, k: float = 1.0) -> None:
    """The weathering of a mill town over a wall from `z0` up to `z1`: soot settled darker
    towards its top and the damp creeping up its foot."""
    a = wall.face.at
    for frac, alpha in ((0.45, 0.07), (0.22, 0.08), (0.08, 0.08)):
        zb = z1 - (z1 - z0) * frac
        lo, hi = wall.extent(zb)
        p.glaze([a(lo, zb), a(hi, zb), a(wall.width, z1), a(0, z1)], TEXTILE_SOOT, alpha * k)
    foot = [a(0, z0), a(wall.width, z0), a(wall.width, z0 + 0.6), a(0, z0 + 0.6)]
    p.glaze(foot, TEXTILE_SOOT, 0.1)


def _textile_quoins(p: Painter, face: Face, long: float, z0: float, z1: float) -> None:
    """Dressed stones up both corners of a wall `long` across, long and short in turn."""
    z, n = z0, 0
    while z + 0.42 <= z1:
        w = 0.56 if n % 2 == 0 else 0.34
        _pane(p, face, 0, w, z + 0.03, z + 0.4, TEXTILE_DRESSING)
        _pane(p, face, long - w, long, z + 0.03, z + 0.4, TEXTILE_DRESSING)
        z, n = z + 0.44, n + 1


def _textile_dressed(
    p: Painter,
    face: Face,
    long: float,
    high: float,
    rng: random.Random,
    plinth: float = 0.5,
    quoins: bool = True,
    soot: float = 1.0,
    foot: float = 0.0,
) -> None:
    """A wall `long` across faced in gritstone from `foot` up to `high` over a darker plinth
    `plinth` high, with quoins up its corners and the soot of the town on it."""
    wall = Wall(face, long, high)
    base = foot + plinth
    _pane(p, face, 0, long, foot, base, shade(TEXTILE_STONE, 0.78))
    _textile_ashlar(p, wall, base, high, rng)
    _textile_soot(p, wall, foot, high, soot)
    _ledge(p, face, 0, long, base, 0.1, 0.14, shade(TEXTILE_STONE, 0.9))
    if quoins:
        _textile_quoins(p, face, long, base, high - 0.3)


def _textile_window(
    p: Painter,
    face: Face,
    s: float,
    z0: float,
    z1: float,
    wide: float,
    head: str = "flat",
    rows: int = 4,
) -> None:
    """A tall mill window `wide` across about `s` along a wall from its sill `z0` up to `z1`,
    under a flat stone lintel, a segmental arch or a round one by `head`: the dark reveal, a
    white frame set back in it, small panes with the sky in the top ones, a stone sill and the
    rain's streak of soot under it."""
    r = wide / 2
    s0, s1 = s - r, s + r
    rise = {"flat": 0.0, "segment": wide * 0.2, "round": r}[head]
    spring = z1 - rise
    if head == "flat":
        _pane(p, face, s0 - 0.16, s1 + 0.16, z1, z1 + 0.34, TEXTILE_DRESSING)
        _pane(p, face, s - 0.12, s + 0.12, z1 + 0.02, z1 + 0.38, shade(TEXTILE_DRESSING, 1.05))
    else:
        band = 0.24 if head == "round" else 0.3
        arch = _arched(s0 - band, s1 + band, spring, spring, rise + band)
        _flat_on(p, face, arch, TEXTILE_DRESSING)
        key = shade(TEXTILE_DRESSING, 1.06)
        _pane(p, face, s - 0.13, s + 0.13, z1 - 0.02, z1 + band + 0.04, key)
    _flat_on(p, face, _arched(s0, s1, z0, spring, rise), shade(TEXTILE_STONE, 0.4))
    f0, f1 = (s0 + 0.1, s1) if face.lit else (s0, s1 - 0.1)
    _flat_on(p, face, _arched(f0, f1, z0, spring, rise * (f1 - f0) / wide), TEXTILE_FRAME)
    g0, g1 = f0 + 0.08, f1 - 0.08
    grise = max(0.0, rise * (g1 - g0) / wide - 0.04)
    top = spring - 0.04
    _flat_on(p, face, _arched(g0, g1, z0 + 0.08, top, grise), TEXTILE_GLASS)
    sky = shade(TEXTILE_GLASS, 1.7)
    glint = [face.at(g0, top), face.at(g0 + (g1 - g0) * 0.7, top)]
    glint.append(face.at(g0, top - (top - z0) * 0.45))
    p.polygon(glint, face.tone(sky))
    centre, half = (g0 + g1) / 2, (g1 - g0) / 2

    def head_at(x: float) -> float:
        if grise <= 0:
            return top
        return top + grise * math.sqrt(max(0.0, 1 - ((x - centre) / half) ** 2))

    for x in (g0 + (g1 - g0) / 3, g0 + 2 * (g1 - g0) / 3):
        _rod(p, face, (x, z0 + 0.08), (x, head_at(x)), 0.08, TEXTILE_FRAME)
    for k in range(1, rows):
        z = z0 + 0.08 + (top - z0 - 0.08) * k / rows
        _rod(p, face, (g0, z), (g1, z), 0.08, TEXTILE_FRAME)
    _ledge(p, face, s0 - 0.14, s1 + 0.14, z0, 0.14, 0.16, TEXTILE_DRESSING)
    streak = [
        face.at(s - 0.25, z0 - 0.16),
        face.at(s + 0.25, z0 - 0.16),
        face.at(s + 0.1, z0 - 1.4),
    ]
    p.glaze(streak, TEXTILE_SOOT, 0.12)


def _textile_doors(
    p: Painter,
    face: Face,
    s: float,
    wide: float,
    tall: float,
    z0: float = 0.0,
    arch: bool = True,
    rise: float | None = None,
) -> None:
    """Double doors of boards painted green `wide` across about `s` along a wall from `z0` up
    `tall`, under a stone arch or lintel."""
    r = wide / 2
    s0, s1 = s - r, s + r
    rise = (r * 0.5 if rise is None else rise) if arch else 0.0
    spring = z0 + tall - rise
    if arch:
        _flat_on(p, face, _arched(s0 - 0.3, s1 + 0.3, spring, spring, rise + 0.3), TEXTILE_DRESSING)
    else:
        _pane(p, face, s0 - 0.2, s1 + 0.2, z0 + tall, z0 + tall + 0.36, TEXTILE_DRESSING)
    _flat_on(p, face, _arched(s0, s1, z0, spring, rise), shade(TEXTILE_STONE, 0.36))
    l0, l1 = (s0 + 0.12, s1) if face.lit else (s0, s1 - 0.12)
    _flat_on(p, face, _arched(l0, l1, z0, spring - 0.04, rise * 0.9), TEXTILE_GREEN)
    mid = (l0 + l1) / 2
    x = l0 + 0.22
    while x < l1 - 0.1:
        _rod(p, face, (x, z0 + 0.05), (x, spring - 0.1), 0.04, shade(TEXTILE_GREEN, 0.72))
        x += 0.24
    _rod(p, face, (mid, z0), (mid, spring + rise * 0.85), 0.07, shade(TEXTILE_GREEN, 0.55))
    for z in (z0 + tall * 0.25, z0 + tall * 0.62):
        _rod(p, face, (l0 + 0.05, z), (l1 - 0.05, z), 0.1, shade(TEXTILE_GREEN, 1.2))


def _textile_cornice(
    p: Painter, f: Frame, face: Face, long: float, z: float, brackets: bool = False
) -> None:
    """The cornice of dressed stone along the top of a wall at `z`, on a row of carved brackets
    if `brackets`, with the shadow it casts on the wall under it."""
    if brackets:
        s = 0.35
        while s < long - 0.3:
            _hall(p, f, face.jut(s, s + 0.22, 0.42), z - 0.95, z - 0.45, TEXTILE_DRESSING)
            s += 0.9
        _ledge(p, face, -0.2, long + 0.2, z, 0.6, 0.45, TEXTILE_DRESSING)
        _shadow(p, face, 0, long, z - 1.4, z - 0.45, 0.18)
        return
    _ledge(p, face, -0.1, long + 0.1, z, 0.3, 0.42, TEXTILE_DRESSING)
    _shadow(p, face, 0, long, z - 0.9, z - 0.42, 0.18)


def _textile_storeys(
    p: Painter,
    f: Frame,
    face: Face,
    long: float,
    floors: tuple[float, ...],
    eaves: float,
    bays: list[float],
    head: str,
    rng: random.Random,
    skip: tuple[float, ...] = (),
    rustic: bool = False,
    brackets: bool = False,
    doors: tuple[float, ...] = (),
) -> None:
    """The face of a mill's wall `long` across: gritstone over a plinth, a string course at every
    floor, a window in every one of `bays` on every floor but those in `skip` and on the ground
    floor those in `doors`, the top floor's lower and plainer, quoins up its corners and a
    cornice under its eaves; its ground floor channelled if `rustic`."""
    _textile_dressed(p, face, long, eaves, rng, floors[0], quoins=not rustic)
    if rustic:
        _pane(p, face, 0, long, floors[0], floors[1] - 0.15, TEXTILE_STONE, k=0.96)
        z = floors[0] + 0.5
        while z < floors[1] - 0.3:
            _rod(p, face, (0, z), (long, z), 0.07, shade(TEXTILE_STONE, 0.62))
            z += 0.5
    for z in floors[1:]:
        _ledge(p, face, 0, long, z - 0.15, 0.08, 0.16, TEXTILE_DRESSING)
    for k, (lo, hi) in enumerate(pairwise((*floors, eaves))):
        storey = hi - lo
        last = k == len(floors) - 1
        z0, z1 = lo + storey * 0.22, hi - storey * (0.38 if last and brackets else 0.2)
        style = "flat" if last else head
        for s in bays:
            if s not in skip and not (k == 0 and s in doors):
                _textile_window(p, face, s, z0, z1, 1.1, style, 3 if last and brackets else 4)
    _textile_cornice(p, f, face, long, eaves, brackets)


def _textile_gable(
    p: Painter, face: Face, wide: float, eaves: float, rise: float, rng: random.Random
) -> None:
    """A gable of gritstone over the end of a block from its eaves up to its ridge, standing a
    little proud of the roof as a parapet under a coping of dressed stone, kneelers at its feet
    and a ball on its apex."""
    apex = eaves + rise + 0.3
    tri = [face.at(0, eaves), face.at(wide, eaves), face.at(wide / 2, apex)]
    p.polygon(tri, face.tone(TEXTILE_STONE))
    _textile_ashlar(p, Wall(face, wide, eaves, apex), eaves, apex - 0.2, rng)
    p.glaze(tri, TEXTILE_SOOT, 0.16)
    top = (wide / 2, apex + 0.15)
    for a, b in (((-0.2, eaves - 0.1), top), (top, (wide + 0.2, eaves - 0.1))):
        _rod(p, face, a, b, 0.36, TEXTILE_DRESSING, 0.08)
    for s in (-0.15, wide - 0.55):
        _pane(p, face, s, s + 0.7, eaves - 0.5, eaves + 0.15, TEXTILE_DRESSING, 0.1)
    x, y = face.at(wide / 2, apex + 0.5)
    q = 0.3 * M
    p.ellipse(x - q, y - q, x + q, y + q, TEXTILE_DRESSING)


def _textile_lights(
    p: Painter, f: Frame, plane: Slope, spots: list[float], b0: float, b1: float
) -> None:
    """Skylights let into a plane of roof at each of `spots` along its eave, from `b0` to `b1`
    in from it: an iron frame, glass with the sky in it and a bar down the middle."""
    for a in spots:
        corners = [(a - 0.6, b0), (a + 0.6, b0), (a + 0.6, b1), (a - 0.6, b1)]
        p.polygon([f.spot(plane.spot(*c)) for c in corners], TEXTILE_IRON)
        inner = [(a - 0.5, b0 + 0.1), (a + 0.5, b0 + 0.1), (a + 0.5, b1 - 0.1), (a - 0.5, b1 - 0.1)]
        p.polygon([f.spot(plane.spot(*c)) for c in inner], TEXTILE_SKYLIGHT)
        _bar(
            p,
            f.spot(plane.spot(a, b0 + 0.1)),
            f.spot(plane.spot(a, b1 - 0.1)),
            0.06 * M,
            TEXTILE_IRON,
        )


def _textile_roof(
    p: Painter,
    f: Frame,
    ground: Ground,
    eaves: float,
    rise: float,
    part: str,
    rng: random.Random,
    lights: int = 0,
) -> None:
    """The slate roof of a block whose ridge runs along its lit wall, ending at parapet gables:
    its back plane, or its front plane with its ridge capped and `lights` skylights in it."""
    u0, u1, v0, v1 = ground
    deep, long, e = v1 - v0, u1 - u0, 0.4
    k = rise / (deep / 2)
    ze = eaves - e * k
    top = ((0.0, deep / 2 + e), (long, deep / 2 + e))
    if part == "back":
        back = Slope((u1, v1 + e, ze), (-1, 0), (0, -1), k, long, top)
        _roof_plane(p, f, back, shade(TEXTILE_SLATE, 0.7), "slate", rng)
        return
    front = Slope((u0, v0 - e, ze), (1, 0), (0, 1), k, long, top)
    _roof_plane(p, f, front, TEXTILE_SLATE, "slate", rng)
    spots = list(np.linspace(0, long, lights + 2)[1:-1])
    _textile_lights(p, f, front, spots, deep * 0.12, deep * 0.3)
    _caps(p, f, front, TEXTILE_SLATE)


def _textile_hip_roof(
    p: Painter, f: Frame, ground: Ground, z: float, pitch: float, part: str, rng: random.Random
) -> tuple[Slope, float]:
    """A hipped roof of slate whose eaves run round `ground` at `z`, every plane climbing `pitch`
    to a ridge along the block's longer side, or to a point over a square: its back and left
    planes, or its front and right ones with lead on the ridge and the hips facing the eye.
    Returns the front plane and the height of the ridge."""
    u0, u1, v0, v1 = ground
    lu, lv = u1 - u0, v1 - v0
    run = min(lu, lv) / 2
    along = ((0.0, 0.0), (run, run), (lu - run, run), (lu, 0.0))
    across = ((0.0, 0.0), (run, run), (lv - run, run), (lv, 0.0))
    front = Slope((u0, v0, z), (1, 0), (0, 1), pitch, lu, along)
    ridge = z + run * pitch
    if part == "back":
        back = Slope((u1, v1, z), (-1, 0), (0, -1), pitch, lu, along)
        left = Slope((u0, v1, z), (0, -1), (1, 0), pitch, lv, across)
        _roof_plane(p, f, back, shade(TEXTILE_SLATE, 0.7), "slate", rng)
        _roof_plane(p, f, left, shade(TEXTILE_SLATE, 0.8), "slate", rng)
        return front, ridge
    right = Slope((u1, v0, z), (0, 1), (-1, 0), pitch, lv, across)
    _roof_plane(p, f, front, TEXTILE_SLATE, "slate", rng)
    _roof_plane(p, f, right, shade(TEXTILE_SLATE, 0.84), "slate", rng)
    lead = shade(TEXTILE_LEAD, 1.1)
    a, b = (u0 + run, v0 + run, ridge + 0.06), (u1 - run, v1 - run, ridge + 0.06)
    if (b[0] - a[0]) + (b[1] - a[1]) > 0.1:
        _rod3(p, f, a, b, 0.2, lead)
    _rod3(p, f, (u1, v0, z + 0.06), (u1 - run, v0 + run, ridge + 0.06), 0.16, lead)
    _rod3(p, f, (u0, v0, z + 0.06), a, 0.16, lead)
    _rod3(p, f, (u1, v1, z + 0.06), b, 0.16, lead)
    return front, ridge


def _textile_hipped(
    p: Painter,
    f: Frame,
    ground: Ground,
    eaves: float,
    rise: float,
    part: str,
    rng: random.Random,
    lights: int = 0,
) -> None:
    """A low hipped roof of slate over a block, Italian fashion, its eaves jutting well out and
    `lights` skylights in its front."""
    u0, u1, v0, v1 = ground
    e = 0.6
    k = rise / (min(u1 - u0, v1 - v0) / 2)
    roof = (u0 - e, u1 + e, v0 - e, v1 + e)
    front, _ = _textile_hip_roof(p, f, roof, eaves - e * k, k, part, rng)
    if part == "front" and lights:
        run = min(u1 - u0, v1 - v0) / 2 + e
        spots = list(np.linspace(run + 1.0, (u1 - u0) + 2 * e - run - 1.0, lights))
        _textile_lights(p, f, front, spots, run * 0.25, run * 0.62)


def _textile_pyramid(
    p: Painter,
    f: Frame,
    ground: Ground,
    z: float,
    rise: float,
    colour: RGB = TEXTILE_SLATE,
    flat: float = 0.0,
) -> tuple[float, float, float]:
    """A roof of slate rising from the four sides of `ground` at `z` by `rise` to a point, or to
    a flat top `flat` across, the courses of slate across its two planes facing the eye and
    lead on the hip between them. Returns its top."""
    u0, u1, v0, v1 = ground
    cu, cv = (u0 + u1) / 2, (v0 + v1) / 2
    h = flat / 2
    a, b, c, d = (u0, v0, z), (u1, v0, z), (u1, v1, z), (u0, v1, z)
    zt = z + rise
    ta, tb, tc, td = (
        (cu - h, cv - h, zt),
        (cu + h, cv - h, zt),
        (cu + h, cv + h, zt),
        (cu - h, cv + h, zt),
    )
    _face(p, f, [d, a, ta, td], colour, 0.6)
    _face(p, f, [c, d, td, tc], colour, 0.6)
    _face(p, f, [a, b, tb, ta], colour, 0.6)
    _face(p, f, [b, c, tc, tb], colour, 0.6)
    for t in (0.2, 0.4, 0.6, 0.8):
        q = [
            tuple(x + (y - x) * t for x, y in zip(lo, hi, strict=True))
            for lo, hi in ((a, ta), (b, tb), (c, tc))
        ]
        _rod3(p, f, q[0], q[1], 0.04, shade(colour, 0.75))
        _rod3(p, f, q[1], q[2], 0.04, shade(colour, 0.6))
    _rod3(p, f, b, tb, 0.14, shade(TEXTILE_LEAD, 1.15))
    if flat > 0:
        _face(p, f, [ta, tb, tc, td], TEXTILE_LEAD, 0.7)
    return cu, cv, zt


def _textile_finial(p: Painter, f: Frame, top: tuple[float, float, float], tall: float) -> None:
    """An iron finial `tall` standing on `top` with a gilt ball on it."""
    u, v, z = top
    _rod3(p, f, (u, v, z), (u, v, z + tall), 0.09, TEXTILE_IRON)
    x, y = f.at(u, v, z + tall * 0.35)
    q = 0.18 * M
    p.ellipse(x - q, y - q, x + q, y + q, TEXTILE_GILT)


def _textile_shed(
    p: Painter,
    f: Frame,
    ground: Ground,
    wall_high: float,
    rise: float,
    teeth: int,
    rng: random.Random,
    side: bool = True,
    windows: tuple[float, ...] = (),
    door: float | None = None,
    front: bool = True,
) -> None:
    """A weaving shed of one storey under a north-light roof: `teeth` ridges running back from its
    lit end, each a slope of slate and a steep face of glass towards the shaded side, the lit end
    of gritstone rising in a saw of gables with coping on them, windows in it at `windows` and
    green doors at `door` along it, and windows down its shaded side if `side`; with no `front`
    it runs on from the back of another shed and its end is not drawn."""
    u0, u1, v0, v1 = ground
    w, deep = (u1 - u0) / teeth, v1 - v0
    peak = 0.74
    lit, shaded = _hall(p, f, ground, 0, wall_high, TEXTILE_STONE)
    if side:
        _textile_dressed(p, shaded, deep, wall_high, rng, 0.4, quoins=False)
        for s in np.arange(1.4, deep - 0.6, 2.4):
            _textile_window(p, shaded, s, 1.1, wall_high - 0.6, 0.9, "flat", rows=3)
    hi = wall_high + rise
    for k in range(teeth):
        a = u0 + k * w
        r, b = a + peak * w, a + w
        tops = ((0, peak * w), (deep, peak * w))
        slope = Slope((a, v0, wall_high), (0, 1), (1, 0), rise / (peak * w), deep, tops)
        _roof_plane(p, f, slope, TEXTILE_SLATE, "slate", rng)
        _face(
            p,
            f,
            [(r, v0, hi), (r, v1, hi), (b, v1, wall_high), (b, v0, wall_high)],
            TEXTILE_ROOF_GLASS,
        )
        m = r + (b - r) * 0.4
        _face(
            p,
            f,
            [(r, v0, hi), (r, v1, hi), (m, v1, hi - rise * 0.4), (m, v0, hi - rise * 0.4)],
            shade(TEXTILE_ROOF_GLASS, 1.14),
        )
        for v in np.arange(v0 + 0.5, v1 - 0.2, 0.55):
            _rod3(p, f, (r, v, hi), (b, v, wall_high), 0.06, shade(TEXTILE_IRON, 1.3))
        mid = r + (b - r) * 0.5
        _rod3(p, f, (mid, v0, hi - rise * 0.5), (mid, v1, hi - rise * 0.5), 0.05, TEXTILE_IRON)
        _rod3(p, f, (r, v0, hi + 0.05), (r, v1, hi + 0.05), 0.16, shade(TEXTILE_SLATE, 1.3))
        _rod3(p, f, (b, v0, wall_high + 0.04), (b, v1, wall_high + 0.04), 0.12, TEXTILE_IRON)
    if not front:
        return
    long = u1 - u0
    _textile_dressed(p, lit, long, wall_high, rng, 0.4, quoins=False, soot=0.8)
    for k in range(teeth):
        s0, sr, s1 = k * w, k * w + peak * w, (k + 1) * w
        tri = [lit.at(s0, wall_high), lit.at(sr, hi + 0.2), lit.at(s1, wall_high)]
        p.polygon(tri, lit.tone(TEXTILE_STONE))
        p.glaze(tri, TEXTILE_SOOT, 0.12)
        _rod(p, lit, (s0 - 0.05, wall_high), (sr, hi + 0.25), 0.28, TEXTILE_DRESSING, 0.06)
        _rod(p, lit, (sr, hi + 0.25), (s1 + 0.05, wall_high), 0.28, TEXTILE_DRESSING, 0.06)
    for s in windows:
        _textile_window(p, lit, s, 1.1, wall_high - 0.6, 1.0, "flat", rows=3)
    if door is not None:
        _textile_doors(p, lit, door, 2.2, 3.0, arch=False)


def _textile_hoist(p: Painter, face: Face, s: float, floors: tuple[float, ...]) -> None:
    """The taking-in doors up a mill's wall at `s` along it, one to every floor over the ground
    with a rail across it, a hood of boards over the top one, and the cathead of the hoist
    jutting out over them with its chain hanging down to a bale of cotton on its way up."""
    for z in floors[1:]:
        _pane(p, face, s - 0.75, s + 0.75, z, z + 2.3, TEXTILE_DRESSING)
        _pane(p, face, s - 0.6, s + 0.6, z, z + 2.2, shade(TEXTILE_STONE, 0.36))
        _pane(p, face, s - 0.5, s + 0.6, z, z + 2.16, TEXTILE_GREEN)
        for x in (s - 0.3, s - 0.05, s + 0.2, s + 0.45):
            _rod(p, face, (x, z + 0.05), (x, z + 2.1), 0.04, shade(TEXTILE_GREEN, 0.72))
        _rod(p, face, (s - 0.6, z + 1.0), (s + 0.6, z + 1.0), 0.07, TEXTILE_IRON, 0.12)
    top = floors[-1] + 2.3
    a = face.at
    hood = [a(s - 1.0, top + 0.2, 0), a(s + 1.0, top + 0.2, 0)]
    hood += [a(s + 1.0, top - 0.1, 1.0), a(s - 1.0, top - 0.1, 1.0)]
    p.polygon(hood, face.tone(shade(TEXTILE_TIMBER, 1.1)))
    _rod(p, face, (s - 1.0, top - 0.1), (s + 1.0, top - 0.1), 0.12, shade(TEXTILE_TIMBER, 0.7), 1.0)
    beam_end = a(s, top - 0.4, 1.6)
    _bar(p, a(s, top - 0.4, 0), beam_end, 0.22 * M, shade(TEXTILE_TIMBER, 0.85))
    bale_top = floors[2] - 0.6
    _bar(p, (beam_end[0], beam_end[1] + 0.1 * M), a(s, bale_top + 1.0, 1.5), 0.06 * M, TEXTILE_IRON)
    u, v = face.ground(s, 1.5)
    _textile_bale(p, face.frame, u - 0.5, v - 0.35, bale_top - 1.0, (1.0, 0.7, 1.0))


def _textile_bale(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    z: float,
    size: tuple[float, float, float] = (1.3, 0.8, 0.9),
) -> None:
    """A bale of raw cotton with its near corner at (u, v, z): white cotton pressed hard in a
    wrapping of jute, bound with iron hoops, its end showing the cotton."""
    lu, lv, h = size
    at = _straight(u, v + lv, z)
    _block(p, f, at, (0, lu), (0, lv), (0, h), TEXTILE_JUTE, shade(TEXTILE_JUTE, 1.1), 0.75)
    end = [(u + lu, v + 0.06, z + 0.06), (u + lu, v + lv - 0.06, z + 0.06)]
    end += [(u + lu, v + lv - 0.06, z + h - 0.06), (u + lu, v + 0.06, z + h - 0.06)]
    _face(p, f, end, TEXTILE_COTTON)
    for t in (0.2, 0.5, 0.8):
        x = u + lu * t
        _rod3(p, f, (x, v, z), (x, v, z + h), 0.05, TEXTILE_IRON)
        _rod3(p, f, (x, v, z + h), (x, v + lv, z + h), 0.05, TEXTILE_IRON)


def _textile_bolt(
    p: Painter, f: Frame, u: float, v: float, z: float, long: float, colour: RGB
) -> None:
    """A bolt of cloth rolled up and lying along u from (u, v, z), its end showing the roll."""
    _cylinder(
        p,
        f,
        (u, v, z + 0.2),
        (u + long, v, z + 0.2),
        0.2,
        colour,
        cap=shade(colour, 0.86),
        steps=10,
        gloss=0.1,
    )


def _textile_tenter(
    p: Painter,
    f: Frame,
    u0: float,
    u1: float,
    v: float,
    cloths: tuple[tuple[RGB, float, float], ...],
    rng: random.Random,
) -> None:
    """A tenter frame standing on the grass along u at `v`: posts of weathered oak with a rail
    along their tops and another near the ground, and on it lengths of dyed cloth stretched taut
    on its hooks to dry, each (colour, from, to) along it, the light catching their long folds
    and the damp darkening their hems."""
    z0, z1 = 0.36, 2.15
    for colour, a, b in cloths:
        _face(p, f, [(a, v, z0), (b, v, z0), (b, v, z1), (a, v, z1)], colour)
        x = a + 0.25
        while x < b - 0.2:
            tone = shade(colour, rng.choice((0.86, 0.92, 1.1, 1.14)))
            _rod3(p, f, (x, v - 0.01, z0 + 0.05), (x + 0.04, v - 0.01, z1 - 0.05), 0.12, tone)
            x += rng.uniform(0.35, 0.7)
        hem = [f.at(a, v - 0.02, z0), f.at(b, v - 0.02, z0)]
        hem += [f.at(b, v - 0.02, z0 + 0.4), f.at(a, v - 0.02, z0 + 0.4)]
        p.glaze(hem, TEXTILE_SOOT, 0.16)
        _rod3(p, f, (a, v - 0.02, z1 - 0.05), (b, v - 0.02, z1 - 0.05), 0.08, shade(colour, 1.3))
    _rod3(p, f, (u0, v - 0.03, z1 + 0.04), (u1, v - 0.03, z1 + 0.04), 0.12, TEXTILE_POST)
    _rod3(
        p, f, (u0, v - 0.03, z0 - 0.04), (u1, v - 0.03, z0 - 0.04), 0.12, shade(TEXTILE_POST, 0.85)
    )
    for x in np.linspace(u0, u1, max(2, round((u1 - u0) / 2.6) + 1)):
        _rod3(p, f, (x, v - 0.05, 0), (x, v - 0.05, z1 + 0.25), 0.13, TEXTILE_POST)
        _rod3(p, f, (x, v - 0.05, 0), (x, v - 0.05, 0.1), 0.22, shade(TEXTILE_POST, 0.6))


def _textile_hand(
    p: Painter, f: Frame, u: float, v: float, look: int = 0, woman: bool = True
) -> None:
    """A mill hand standing at (u, v), a touch over true size: a woman in a long dark skirt and a
    white apron with a shawl over her head and shoulders, or a man in a jacket and a flat cap."""
    coat, wrap = TEXTILE_CLOTHES[look % len(TEXTILE_CLOTHES)]
    x, y = f.at(u, v)
    s = 1.15 * M

    def poly(points: list[tuple[float, float]], colour: RGB) -> None:
        p.polygon([(x + a * s, y - b * s) for a, b in points], colour)

    p.blob(x - 0.3 * s, y - 0.08 * s, x + 0.36 * s, y + 0.1 * s, (60, 52, 40))
    if woman:
        poly([(-0.3, 0), (0.3, 0), (0.2, 0.95), (-0.2, 0.95)], coat)
        poly([(0.06, 0), (0.3, 0), (0.2, 0.95), (0.06, 0.95)], shade(coat, 0.75))
        poly([(-0.16, 0.1), (0.04, 0.1), (0.04, 0.95), (-0.14, 0.95)], (232, 228, 216))
        poly([(-0.2, 0.92), (0.2, 0.92), (0.18, 1.45), (-0.18, 1.45)], shade(coat, 1.2))
        poly([(-0.27, 1.05), (0.27, 1.05), (0.2, 1.5), (0.0, 1.78), (-0.2, 1.5)], wrap)
        poly([(0.05, 1.05), (0.27, 1.05), (0.2, 1.5), (0.05, 1.7)], shade(wrap, 0.78))
        p.blob(x - 0.11 * s, y - 1.66 * s, x + 0.11 * s, y - 1.42 * s, TEXTILE_SKIN)
        return
    for d, k in ((-0.1, 1.0), (0.1, 0.8)):
        _bar(p, (x + d * s, y), (x + d * s, y - 0.85 * s), 0.16 * s, shade((58, 56, 60), k))
    poly([(-0.24, 0.8), (0.24, 0.8), (0.21, 1.48), (-0.21, 1.48)], coat)
    poly([(0.06, 0.8), (0.24, 0.8), (0.21, 1.48), (0.06, 1.48)], shade(coat, 0.75))
    p.blob(x - 0.12 * s, y - 1.75 * s, x + 0.12 * s, y - 1.47 * s, TEXTILE_SKIN)
    p.blob(x - 0.16 * s, y - 1.82 * s, x + 0.17 * s, y - 1.66 * s, (70, 66, 62))
    p.blob(x - 0.02 * s, y - 1.74 * s, x + 0.24 * s, y - 1.68 * s, (56, 52, 50))


def _textile_cart(p: Painter, f: Frame, u: float, v: float, load: str, rng: random.Random) -> None:
    """A mill's lorry standing along u at (u, v), its horse in the shafts towards +u: four wheels
    under a flat bed loaded with bales of raw cotton coming in, or with bolts of cloth dyed in
    indigo, madder and weld going out, by `load`."""
    at = _straight(u, v)
    body = (92, 70, 52)
    for a, r in ((0.6, 0.42), (2.6, 0.5)):
        _lux_wheel(p, f, at, a, -0.7, r, body)
    _block(p, f, at, (0.0, 3.3), (-0.75, 0.75), (0.9, 1.05), body, shade(body, 1.2), 0.7)
    if load == "bales":
        for dv in (0.02, -0.7):
            for a0 in (0.1, 1.7):
                _textile_bale(p, f, u + a0, v + dv, 1.05, (1.45, 0.7, 0.85))
        _textile_bale(p, f, u + 0.9, v - 0.35, 1.9, (1.45, 0.7, 0.8))
    else:
        for dv in (0.5, 0.1, -0.3, -0.7):
            _textile_bolt(p, f, u + 0.15, v + dv, 1.05, 3.0, TEXTILE_INDIGO)
        for dv in (0.3, -0.1, -0.5):
            _textile_bolt(p, f, u + 0.3, v + dv, 1.4, 2.7, TEXTILE_MADDER)
        _textile_bolt(p, f, u + 0.5, v + 0.1, 1.75, 2.3, TEXTILE_WELD)
    for side in (-0.55, 0.55):
        _rod3(p, f, at(3.3, side, 1.0), at(5.4, side * 0.8, 1.25), 0.08, shade(body, 0.8))
    _lux_horse(p, f, _straight(u + 4.7, v), (118, 84, 58), (46, 36, 30))
    for a, r in ((0.6, 0.42), (2.6, 0.5)):
        _lux_wheel(p, f, at, a, 0.7, r, body)


def _textile_pier(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """A gate pier of dressed stone at (u, v) under a cap and a ball."""
    lit, side = _hall(p, f, (u - 0.4, u + 0.4, v - 0.4, v + 0.4), 0, 2.6, TEXTILE_DRESSING)
    for face in (lit, side):
        _textile_ashlar(p, Wall(face, 0.8, 2.6), 0.0, 2.3, rng, TEXTILE_DRESSING)
    cap = (u - 0.5, u + 0.5, v - 0.5, v + 0.5)
    _hall(p, f, cap, 2.6, 2.85, TEXTILE_DRESSING, shade(TEXTILE_DRESSING, 1.06))
    x, y = f.at(u, v, 3.2)
    q = 0.34 * M
    p.ellipse(x - q, y - q, x + q, y + q, TEXTILE_DRESSING)


def _textile_gate(p: Painter, f: Frame, u0: float, u1: float, v: float, rng: random.Random) -> None:
    """Two gate piers of dressed stone with ball tops either side of the way into the yard,
    from `u0` to `u1` along u at `v`, their iron gates folded back."""
    for u in (u0, u1):
        _textile_pier(p, f, u, v, rng)
    for u in (u0 + 0.4, u1 - 0.4):
        for k in range(6):
            t = k / 5
            _rod3(
                p, f, (u, v - 0.4 - 1.4 * t, 0.1), (u, v - 0.4 - 1.4 * t, 2.0), 0.06, TEXTILE_IRON
            )
        _rod3(p, f, (u, v - 0.4, 2.0), (u, v - 1.8, 2.0), 0.08, TEXTILE_IRON)
        _rod3(p, f, (u, v - 0.4, 0.3), (u, v - 1.8, 0.3), 0.08, TEXTILE_IRON)


def _textile_smoke(p: Painter, x: float, y: float, puffs: int, size: float = 1.0) -> None:
    """Soft grey coal smoke rising from (x, y) and drifting off a little to the right."""
    for i in range(puffs):
        r = (0.7 + 0.35 * i) * M * size
        cx = x + (0.3 * i + 0.1 * i * i) * M * size
        cy = y - (1.0 + 1.4 * i) * M * size
        p.soft([(cx - r, cy - r, cx + r, cy + r)], TEXTILE_SMOKE, 0.9 - 0.14 * i, 0.5)


def _textile_band(
    p: Painter,
    f: Frame,
    centre: tuple[float, float],
    z0: float,
    z1: float,
    r0: float,
    colour: RGB,
    r1: float | None = None,
    steps: int = 8,
) -> None:
    """The sides of an upright octagon round `centre` from `z0` to `z1`, `r0` round at its foot
    and `r1` at its top, toned by the way each side faces and with no top: a stretch of a
    chimney's shaft or an iron hoop round it."""
    r1 = r0 if r1 is None else r1
    u, v = centre
    turns = np.linspace(0, 2 * math.pi, steps + 1) + math.pi / steps
    for t0, t1 in pairwise(turns):
        mid = (t0 + t1) / 2
        if math.cos(mid) - math.sin(mid) <= 0:
            continue
        quad = [
            (u + r0 * math.cos(t0), v + r0 * math.sin(t0), z0),
            (u + r0 * math.cos(t1), v + r0 * math.sin(t1), z0),
            (u + r1 * math.cos(t1), v + r1 * math.sin(t1), z1),
            (u + r1 * math.cos(t0), v + r1 * math.sin(t0), z1),
        ]
        _face(p, f, quad, colour)


def _textile_pedestal(
    p: Painter, f: Frame, u: float, v: float, half: float, high: float, rng: random.Random
) -> None:
    """The square pedestal of dressed gritstone a chimney stands on, a sunk panel in each face and
    a moulded cap over them."""
    lit, side = _hall(p, f, (u - half, u + half, v - half, v + half), 0, high, TEXTILE_STONE)
    for face in (lit, side):
        _textile_dressed(p, face, 2 * half, high, rng, 0.6, soot=0.7)
        _pane(p, face, 0.35, 2 * half - 0.35, 1.2, high - 0.9, shade(TEXTILE_STONE, 0.92))
        _shadow(p, face, 0.35, 2 * half - 0.35, high - 1.1, high - 0.9, 0.2)
    top = (u - half - 0.2, u + half + 0.2, v - half - 0.2, v + half + 0.2)
    _hall(p, f, top, high, high + 0.4, TEXTILE_DRESSING, shade(TEXTILE_DRESSING, 1.05))


def _textile_chimney(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    tall: float,
    base: float,
    rng: random.Random,
    ornate: bool = False,
) -> None:
    """The mill chimney: a square pedestal of gritstone, an octagonal shaft tapering up from it,
    blackened by its smoke towards the top and bound with iron hoops, and a crown corbelled out
    round its mouth, smoking; `ornate`, a band of dark stone in a chequer round its middle and
    a taller crown with a frieze of arches under its cap."""
    plinth = 4.4 if not ornate else 5.6
    _textile_pedestal(p, f, u, v, base, plinth, rng)
    r0, r1 = base * 0.8, base * 0.56
    z0, shaft = plinth + 0.4, tall - (1.8 if not ornate else 3.0)
    tones = (1.0, 0.94, 0.86, 0.76, 0.64)
    for k, tone in enumerate(tones):
        za = z0 + (shaft - z0) * k / len(tones)
        zb = z0 + (shaft - z0) * (k + 1) / len(tones)
        ra = r0 + (r1 - r0) * k / len(tones)
        rb = r0 + (r1 - r0) * (k + 1) / len(tones)
        _textile_band(p, f, (u, v), za, zb, ra, shade(TEXTILE_STONE, tone), rb)

    def radius(z: float) -> float:
        return r0 + (r1 - r0) * (z - z0) / (shaft - z0)

    if ornate:
        for z in (z0 + (shaft - z0) * 0.46, z0 + (shaft - z0) * 0.52):
            _textile_band(
                p, f, (u, v), z, z + 0.7, radius(z) + 0.02, (92, 70, 58), radius(z + 0.7) + 0.02
            )
        _textile_band(
            p,
            f,
            (u, v),
            z0 + (shaft - z0) * 0.49,
            z0 + (shaft - z0) * 0.49 + 0.6,
            radius(z0 + (shaft - z0) * 0.49) + 0.03,
            TEXTILE_DRESSING,
        )
    for t in (0.3, 0.68, 0.9):
        z = z0 + (shaft - z0) * t
        _textile_band(p, f, (u, v), z, z + 0.12, radius(z) + 0.03, TEXTILE_IRON)
    crown = shade(TEXTILE_STONE, 0.6)
    _textile_band(p, f, (u, v), shaft, shaft + 0.7, r1, crown, r1 + 0.4)
    if ornate:
        _textile_band(p, f, (u, v), shaft + 0.7, tall - 0.5, r1 + 0.4, shade(crown, 0.95))
        for k in range(8):
            t = math.pi / 8 + k * math.pi / 4 + math.pi / 8
            if math.cos(t) - math.sin(t) <= 0.2:
                continue
            cx, cv = u + (r1 + 0.42) * math.cos(t), v + (r1 + 0.42) * math.sin(t)
            _rod3(p, f, (cx, cv, shaft + 1.0), (cx, cv, tall - 1.1), 0.22, TEXTILE_DARK)
        _textile_band(
            p, f, (u, v), tall - 0.9, tall - 0.5, r1 + 0.5, shade(TEXTILE_DRESSING, 0.8), r1 + 0.6
        )
    else:
        _textile_band(p, f, (u, v), shaft + 0.7, tall - 0.3, r1 + 0.4, shade(crown, 0.95))
    _textile_band(p, f, (u, v), tall - 0.42, tall - 0.3, r1 + 0.44, TEXTILE_IRON)
    rim = r1 + (0.6 if ornate else 0.5)
    _cylinder(p, f, (u, v, tall - 0.3), (u, v, tall), rim, crown, steps=8, cap=crown)
    x, y = f.at(u, v, tall)
    q = r1 * M
    p.ellipse(x - q, y - q / 2, x + q, y + q / 2, (26, 22, 22))
    _textile_smoke(p, x + 0.2 * M, y, 4)


def _textile_arcade(
    p: Painter, face: Face, long: float, z0: float, z1: float, count: int, wide: float, open_: bool
) -> None:
    """A row of `count` round arches along a wall `long` across from `z0` to `z1`: open to the
    dark inside, on little columns, or blind ones sunk into the wall."""
    for k in range(count):
        s = long * (k + 0.5) / count
        r = wide / 2
        spring = z1 - r
        _flat_on(
            p, face, _arched(s - r - 0.16, s + r + 0.16, spring, spring, r + 0.16), TEXTILE_DRESSING
        )
        inside = TEXTILE_DARK if open_ else shade(TEXTILE_STONE, 0.6)
        _flat_on(p, face, _arched(s - r, s + r, z0, spring, r), inside)
        if open_:
            _flat_on(
                p, face, _arched(s - r, s - r + 0.2, z0, spring, 0.0), shade(TEXTILE_STONE, 0.55)
            )
        _ledge(p, face, s - r - 0.12, s + r + 0.12, z0, 0.12, 0.14, TEXTILE_DRESSING)


def _textile_campanile(
    p: Painter, f: Frame, u: float, v: float, half: float, tall: float, rng: random.Random
) -> None:
    """The mill chimney built as an Italian bell tower: a square shaft of gritstone on a broad
    base, pilasters up its corners and string courses across it, blackening as it climbs, a
    belfry stage of open round arches under a bracketed cornice, and the flue smoking out of a
    parapet on its top."""
    base = (u - half - 0.6, u + half + 0.6, v - half - 0.6, v + half + 0.6)
    lit, side = _hall(p, f, base, 0, 4.0, TEXTILE_STONE)
    for face in (lit, side):
        _textile_dressed(p, face, 2 * half + 1.2, 4.0, rng, 0.6, soot=0.6)
    _hall(
        p,
        f,
        (base[0] - 0.1, base[1] + 0.1, base[2] - 0.1, base[3] + 0.1),
        4.0,
        4.4,
        TEXTILE_DRESSING,
        shade(TEXTILE_DRESSING, 1.05),
    )
    stage = tall - 8.0
    ground = (u - half, u + half, v - half, v + half)
    lit, side = _hall(p, f, ground, 4.4, stage, TEXTILE_STONE)
    wide = 2 * half
    for face in (lit, side):
        wall = Wall(face, wide, stage)
        _textile_ashlar(p, wall, 4.4, stage, rng)
        for k, frac in enumerate((0.0, 0.3, 0.55, 0.78)):
            zb = 4.4 + (stage - 4.4) * frac
            p.glaze(
                [face.at(0, zb), face.at(wide, zb), face.at(wide, stage), face.at(0, stage)],
                TEXTILE_SOOT,
                0.08 + 0.02 * k,
            )
        for s0, s1 in ((0, 0.5), (wide - 0.5, wide)):
            _pane(p, face, s0, s1, 4.4, stage, TEXTILE_DRESSING, 0.06, k=0.92)
        z = 4.4 + (stage - 4.4) / 3
        while z < stage - 1:
            _ledge(p, face, -0.05, wide + 0.05, z, 0.12, 0.25, TEXTILE_DRESSING)
            z += (stage - 4.4) / 3
        for z in (8.0, 16.0, 24.0):
            if z < stage - 3:
                _flat_on(p, face, _arched(half - 0.18, half + 0.18, z, z + 1.0, 0.18), TEXTILE_DARK)
    top = stage + 4.6
    bell = (u - half - 0.25, u + half + 0.25, v - half - 0.25, v + half + 0.25)
    _hall(p, f, bell, stage - 0.4, stage, TEXTILE_DRESSING, None)
    lit, side = _hall(p, f, bell, stage, top, shade(TEXTILE_STONE, 0.7))
    for face in (lit, side):
        _textile_arcade(p, face, wide + 0.5, stage + 0.5, top - 0.7, 3, 0.85, True)
        _textile_cornice(p, f, face, wide + 0.5, top, brackets=True)
    cap = (u - half + 0.3, u + half - 0.3, v - half + 0.3, v + half - 0.3)
    lit, side = _hall(
        p, f, cap, top, top + 1.2, shade(TEXTILE_STONE, 0.6), shade(TEXTILE_STONE, 0.5)
    )
    _hall(
        p,
        f,
        (cap[0] - 0.15, cap[1] + 0.15, cap[2] - 0.15, cap[3] + 0.15),
        top + 1.2,
        top + 1.45,
        shade(TEXTILE_DRESSING, 0.7),
        shade(TEXTILE_DRESSING, 0.62),
    )
    x, y = f.at(u, v, top + 1.45)
    q = (half - 0.6) * M
    p.polygon([(x - q, y), (x, y - q / 2), (x + q, y), (x, y + q / 2)], (26, 22, 22))
    _textile_smoke(p, x + 0.2 * M, y, 4, 1.2)


def _textile_engine_house(
    p: Painter,
    f: Frame,
    ground: Ground,
    high: float,
    rise: float,
    rng: random.Random,
    side_windows: tuple[float, ...],
) -> None:
    """The engine house at the end of the mill, where the beam engine works: a tall block of
    gritstone whose gable faces the yard, with tall round-headed windows to light the engine, a
    slate roof ending against the mill's wall at its back and a stone parapet on its gable."""
    u0, u1, v0, v1 = ground
    wide, deep = u1 - u0, v1 - v0
    e = 0.35
    k = rise / (wide / 2)
    top = ((0.0, wide / 2 + e), (deep, wide / 2 + e))
    back = Slope((u0, v1, high), (0, -1), (1, 0), k, deep, ((0.0, wide / 2), (deep, wide / 2)))
    _roof_plane(p, f, back, shade(TEXTILE_SLATE, 0.8), "slate", rng)
    lit, side = _hall(p, f, ground, 0, high, TEXTILE_STONE)
    for face, long in ((lit, wide), (side, deep)):
        _textile_dressed(p, face, long, high, rng)
    _textile_window(p, lit, wide / 2, 1.6, high - 1.0, min(1.8, wide * 0.4), "round", rows=7)
    for s in side_windows:
        _textile_window(p, side, s, 1.6, high - 1.0, 1.5, "round", rows=7)
    _textile_cornice(p, f, side, deep, high)
    front = Slope((u1 + e, v0, high - e * k), (0, 1), (-1, 0), k, deep, top)
    _roof_plane(p, f, front, TEXTILE_SLATE, "slate", rng)
    _caps(p, f, front, TEXTILE_SLATE)
    _textile_gable(p, lit, wide, high, rise, rng)


def _textile_boiler_house(
    p: Painter, f: Frame, ground: Ground, high: float, rise: float, rng: random.Random
) -> None:
    """The boiler house behind the engine house: a low block of gritstone under a slate roof whose
    ridge runs back, ending against the mill's wall, a door to the stoke hole and soot all over
    it."""
    u0, u1, v0, v1 = ground
    wide, deep = u1 - u0, v1 - v0
    e = 0.3
    k = rise / (wide / 2)
    top = ((0.0, wide / 2 + e), (deep, wide / 2 + e))
    back = Slope((u0, v1, high), (0, -1), (1, 0), k, deep, ((0.0, wide / 2), (deep, wide / 2)))
    _roof_plane(p, f, back, shade(TEXTILE_SLATE, 0.8), "slate", rng)
    _, side = _hall(p, f, ground, 0, high, TEXTILE_STONE)
    _textile_dressed(p, side, deep, high, rng, 0.4, quoins=False, soot=1.6)
    _textile_doors(p, side, deep * 0.6, 1.4, 2.4, arch=False)
    front = Slope((u1 + e, v0, high - e * k), (0, 1), (-1, 0), k, deep, top)
    _roof_plane(p, f, front, shade(TEXTILE_SLATE, 0.92), "slate", rng)
    _caps(p, f, front, TEXTILE_SLATE)


def _textile_coal(p: Painter, f: Frame, u: float, v: float, r: float, rng: random.Random) -> None:
    """A heap of coal for the boilers tipped on the ground at (u, v), `r` metres round: a low
    black mound lit on its left, lumps glinting on it."""
    x, y = f.at(u, v)
    m = M * r
    coal = (46, 44, 48)
    p.polygon(
        [
            (x - 1.4 * m, y),
            (x - 0.5 * m, y - 0.62 * m),
            (x + 0.2 * m, y - 0.72 * m),
            (x + 1.4 * m, y),
            (x, y + 0.55 * m),
        ],
        coal,
    )
    p.polygon(
        [
            (x + 0.2 * m, y - 0.72 * m),
            (x + 1.4 * m, y),
            (x, y + 0.55 * m),
            (x - 0.1 * m, y - 0.3 * m),
        ],
        shade(coal, 0.7),
    )
    for _ in range(14):
        dx, dy = rng.uniform(-1.0, 0.9), rng.uniform(-0.5, 0.3)
        q = rng.uniform(0.08, 0.14) * M
        cx, cy = x + dx * m, y + dy * m
        p.blob(
            cx - q,
            cy - q * 0.7,
            cx + q,
            cy + q * 0.7,
            rng.choice(((78, 78, 86), (30, 30, 32), (96, 98, 108))),
        )


def _textile_tower(
    p: Painter, f: Frame, ground: Ground, high: float, cap: float, rng: random.Random
) -> None:
    """The stair tower standing out of the mill's front: gritstone with quoins, its door at the
    foot, small windows lighting the stairs, a cornice and a pyramid of slate on top under an
    iron finial."""
    u0, u1, v0, v1 = ground
    wide, deep = u1 - u0, v1 - v0
    lit, side = _hall(p, f, ground, 0, high, TEXTILE_STONE)
    for face, long in ((lit, wide), (side, deep)):
        _textile_dressed(p, face, long, high, rng)
        _ledge(p, face, -0.15, long + 0.15, high, 0.3, 0.45, TEXTILE_DRESSING)
    _textile_doors(p, lit, wide / 2, 1.5, 2.8)
    z = 4.4
    while z < high - 2.5:
        _textile_window(p, lit, wide / 2, z, z + 1.3, 0.7, "round", rows=3)
        z += 3.1
    _textile_window(p, side, deep / 2, high - 2.4, high - 1.0, 0.6, "round", rows=2)
    e = 0.35
    roof = (u0 - e, u1 + e, v0 - e, v1 + e)
    _textile_hip_roof(p, f, roof, high, cap / ((wide + 2 * e) / 2), "back", rng)
    _, ridge = _textile_hip_roof(p, f, roof, high, cap / ((wide + 2 * e) / 2), "front", rng)
    _textile_finial(p, f, ((u0 + u1) / 2, (v0 + v1) / 2, ridge), 1.4)


def _textile_landings(floors: tuple[float, ...], high: float) -> list[float]:
    """The floors of a tower standing on a mill's `floors`, carried on a storey at a time over
    the mill's roof up to `high`, and its top."""
    levels = list(floors[1:])
    while levels[-1] + 3.2 < high - 1.0:
        levels.append(levels[-1] + 3.2)
    return [*levels, high]


def _textile_water_tower(
    p: Painter, f: Frame, ground: Ground, high: float, floors: tuple[float, ...], rng: random.Random
) -> None:
    """The stair and water tower in the middle of the mill's front: gritstone with quoins, the
    mill's door at its foot under a carved arch, a window lighting each landing, the tank stage
    over the roof with blind arches in its sides, and a pavilion roof of slate on top with iron
    cresting round its flat and a weather vane."""
    u0, u1, v0, v1 = ground
    wide, deep = u1 - u0, v1 - v0
    lit, side = _hall(p, f, ground, 0, high, TEXTILE_STONE)
    for face, long in ((lit, wide), (side, deep)):
        _textile_dressed(p, face, long, high, rng, floors[0])
    levels = _textile_landings(floors, high)
    for face, long in ((lit, wide), (side, deep)):
        for z in levels[:-1]:
            _ledge(p, face, 0, long, z - 0.15, 0.1, 0.18, TEXTILE_DRESSING)
    _textile_doors(p, lit, wide / 2, 2.0, 3.2, rise=1.0)
    for lo, hi in pairwise(levels):
        _textile_window(p, lit, wide / 2, lo + 0.8, hi - 0.7, 1.2, "segment")
    for lo, hi in pairwise(levels[1:]):
        _textile_window(p, side, deep / 2, lo + 1.0, hi - 1.0, 0.8, "segment", rows=3)
    tank = (u0 - 0.3, u1 + 0.3, v0 - 0.3, v1 + 0.3)
    _hall(p, f, tank, high - 0.3, high, TEXTILE_DRESSING, None)
    top = high + 3.4
    lit, side = _hall(p, f, tank, high, top, TEXTILE_STONE)
    for face, long in ((lit, wide + 0.6), (side, deep + 0.6)):
        _textile_dressed(p, face, long, top, rng, 0.2, foot=high)
        _textile_arcade(p, face, long, high + 0.6, top - 0.6, 2, 1.0, False)
        _textile_cornice(p, f, face, long, top)
    roof = (tank[0] - 0.3, tank[1] + 0.3, tank[2] - 0.3, tank[3] + 0.3)
    cu, cv, zt = _textile_pyramid(p, f, roof, top, 2.8, flat=1.6)
    h = 0.8
    corners = [(cu - h, cv - h, zt), (cu + h, cv - h, zt), (cu + h, cv + h, zt)]
    for a, b in pairwise(corners):
        _rod3(p, f, (a[0], a[1], zt + 0.55), (b[0], b[1], zt + 0.55), 0.06, TEXTILE_IRON)
        for t in np.linspace(0, 1, 6):
            q = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, zt)
            _rod3(p, f, q, (q[0], q[1], zt + 0.7), 0.05, TEXTILE_IRON)
    _rod3(p, f, (cu, cv, zt), (cu, cv, zt + 2.0), 0.08, TEXTILE_IRON)
    _rod3(p, f, (cu - 0.5, cv + 0.5, zt + 1.7), (cu + 0.5, cv - 0.5, zt + 1.7), 0.05, TEXTILE_IRON)
    vane = [
        f.at(cu, cv, zt + 2.0),
        f.at(cu + 0.7, cv + 0.7, zt + 1.9),
        f.at(cu + 0.7, cv + 0.7, zt + 2.2),
    ]
    p.polygon(vane, TEXTILE_GILT)


def _textile_belvedere(
    p: Painter, f: Frame, ground: Ground, high: float, floors: tuple[float, ...], rng: random.Random
) -> None:
    """One of the two towers over the mill's door, Italian fashion: gritstone with quoins and a
    round-headed window on every floor, rising over the roof to a belvedere of open arches under
    a bracketed cornice and a low pyramid of slate with an iron finial."""
    u0, u1, v0, v1 = ground
    wide, deep = u1 - u0, v1 - v0
    lit, side = _hall(p, f, ground, 0, high, TEXTILE_STONE)
    levels = _textile_landings(floors, high)
    for face, long in ((lit, wide), (side, deep)):
        _textile_dressed(p, face, long, high, rng, floors[0])
        for z in levels[:-1]:
            _ledge(p, face, -0.05, long + 0.05, z - 0.15, 0.12, 0.2, TEXTILE_DRESSING)
        for lo, hi in pairwise(levels):
            _textile_window(p, face, long / 2, lo + 0.7, hi - 0.6, 1.0, "round")
        _ledge(p, face, -0.1, long + 0.1, high, 0.25, 0.3, TEXTILE_DRESSING)
    top = high + 3.6
    lit, side = _hall(p, f, ground, high, top, TEXTILE_STONE)
    for face, long in ((lit, wide), (side, deep)):
        _textile_dressed(p, face, long, top, rng, 0.15, foot=high)
        _textile_arcade(p, face, long, high + 0.5, top - 0.5, 2, 1.05, True)
        _textile_cornice(p, f, face, long, top, brackets=True)
    roof = (u0 - 0.6, u1 + 0.6, v0 - 0.6, v1 + 0.6)
    pitch = 2.0 / ((wide + 1.2) / 2)
    _textile_hip_roof(p, f, roof, top, pitch, "back", rng)
    _, ridge = _textile_hip_roof(p, f, roof, top, pitch, "front", rng)
    _textile_finial(p, f, ((u0 + u1) / 2, (v0 + v1) / 2, ridge), 1.6)


def _textile_mill_block(
    p: Painter,
    f: Frame,
    ground: Ground,
    floors: tuple[float, ...],
    eaves: float,
    rise: float,
    rng: random.Random,
    head: str = "flat",
    skip: tuple[float, ...] = (),
    lights: int = 0,
    italian: bool = False,
    doors: tuple[float, ...] = (),
    between: bool = False,
) -> tuple[Face, Face]:
    """The mill itself: storeys of gritstone with a window in every bay on every floor, under a
    slate roof with a parapet gable to the shaded side, or Italian fashion with round-headed
    windows over a channelled ground floor, a bracketed cornice and a low hipped roof; standing
    `between` two taller blocks, its roof runs straight on to their walls at both ends. Returns
    its lit and shaded walls."""
    u0, u1, v0, v1 = ground
    long, deep = u1 - u0, v1 - v0
    roof = _textile_hipped if italian and not between else _textile_roof
    roof(p, f, ground, eaves, rise, "back", rng)
    lit, side = _hall(p, f, ground, 0, eaves, TEXTILE_STONE)
    bays = [1.25 + 2.5 * k for k in range(round(long / 2.5))]
    n = round(deep / 2.5)
    side_bays = [deep / 2 + 2.5 * (k - (n - 1) / 2) for k in range(n)]
    _textile_storeys(p, f, lit, long, floors, eaves, bays, head, rng, skip, italian, italian, doors)
    _textile_storeys(p, f, side, deep, floors, eaves, side_bays, head, rng, (), italian, italian)
    roof(p, f, ground, eaves, rise, "front", rng, lights)
    if not italian and not between:
        _textile_gable(p, side, deep, eaves, rise, rng)
    return lit, side


def _textile_shade(p: Painter, f: Frame, ground: Ground, reach: float) -> None:
    """The shadow a block throws on the ground beyond its shaded wall."""
    _, u1, v0, v1 = ground
    shadow = [f.at(u1, v0), f.at(u1 + reach, v0 + reach * 0.5)]
    shadow += [f.at(u1 + reach, v1 + reach * 0.5), f.at(u1, v1)]
    p.glaze(shadow, TEXTILE_SOOT, 0.22)


def textile_mill() -> Sprite:
    """A Pennine cotton mill of about 1800: four storeys of honey gritstone darkened by soot with
    rows of small-paned windows, a stair tower under a slate pyramid, taking-in doors up its front
    with a bale of cotton swinging on the hoist, a weaving shed under a sawtooth of slate and
    glass, an engine house with tall round-headed windows, an octagonal chimney smoking, a cart
    of cotton bales at the door, and indigo, madder and weld cloth drying on a tenter frame on
    the grass."""
    rng = random.Random(1784)
    p, f = _textile_frame(54, 46, (25, 31), (8.0, 2.0))
    floors = (0.5, 3.6, 6.7, 9.8)
    yard = [(1.5, 0.0), (20.0, 0.0), (20.5, 2.0), (25.0, 2.0), (25.5, -2.5), (21.0, -6.5)]
    yard += [(12.0, -7.0), (3.0, -4.5)]
    grounds.lay_ground(p, f, yard, "setts", seed=3)
    grounds.lay_ground(
        p, f, [(-7.6, -3.0), (-4.4, -3.0), (-4.0, -5.2), (-7.4, -5.6)], "earth", seed=5
    )
    grounds.lay_ground(
        p, f, [(24.5, 8.4), (28.5, 8.6), (28.4, 12.6), (24.5, 12.4)], "cinders", seed=6
    )
    _textile_shed(
        p, f, (-12.0, 0.0, -3.0, 9.0), 4.0, 2.2, 4, rng, windows=(1.5, 4.5, 10.5), door=7.4
    )
    lit, _ = _textile_mill_block(
        p, f, (0.0, 20.0, 0.0, 10.0), floors, 12.9, 2.4, rng, skip=(3.75, 13.75)
    )
    _textile_hoist(p, lit, 3.75, floors)
    _textile_doors(p, lit, 3.75, 2.0, 2.9)
    _textile_boiler_house(p, f, (20.0, 24.5, 8.0, 12.4), 4.2, 1.6, rng)
    _textile_coal(p, f, 26.4, 10.4, 1.3, rng)
    _textile_chimney(p, f, 27.0, 14.0, 27.0, 1.5, rng)
    _textile_shade(p, f, (20.0, 24.5, 2.0, 8.0), 2.5)
    _textile_engine_house(p, f, (20.0, 24.5, 2.0, 8.0), 9.0, 2.0, rng, (1.8, 4.2))
    _textile_tower(p, f, (12.4, 15.1, -2.4, 0.0), 15.4, 2.6, rng)
    cloths = (
        (TEXTILE_INDIGO, -12.2, -8.7),
        (TEXTILE_MADDER, -8.5, -5.1),
        (TEXTILE_WELD, -4.9, -1.8),
    )
    _textile_tenter(p, f, -12.4, -1.6, -6.2, cloths, rng)
    for u, v in ((2.4, -2.6), (3.9, -2.9)):
        _textile_bale(p, f, u, v, 0.0)
    _textile_cart(p, f, 7.0, -4.4, "bales", rng)
    _textile_hand(p, f, 12.8, -3.6, 0)
    _textile_hand(p, f, 14.6, -3.2, 1, woman=False)
    _textile_hand(p, f, -6.2, -4.4, 2)
    return p.sprite()


def big_textile_mill() -> Sprite:
    """A Lancashire cotton mill of the 1860s: five storeys of gritstone with segmental-arched
    windows in long rows, a water tower in the middle of its front under a pavilion roof with
    iron cresting, taking-in doors with the hoist, skylights in its slate roof, a long weaving
    shed under a sawtooth of slate and glass, a tall engine house, a soaring octagonal chimney
    with a chequered band and a crown of arches, gate piers to a yard of setts where a cart of
    cotton bales comes in and one of cloth goes out, and tenter frames of indigo, madder and weld
    cloth on the grass."""
    rng = random.Random(1862)
    p, f = _textile_frame(64, 60, (30, 41), (11.0, 1.0))
    floors = (0.6, 3.8, 7.0, 10.2, 13.4)
    eaves = 16.6
    yard = [(1.0, 0.0), (30.0, 0.0), (30.5, 1.5), (35.8, 1.5), (36.4, -4.0), (31.0, -10.5)]
    yard += [(18.6, -12.6), (13.4, -12.8), (4.0, -9.5), (0.5, -5.0)]
    grounds.lay_ground(p, f, yard, "setts", seed=11)
    grounds.lay_ground(
        p, f, [(-7.0, -4.0), (-3.6, -4.0), (-3.2, -6.4), (-6.8, -6.8)], "earth", seed=12
    )
    grounds.lay_ground(
        p, f, [(35.6, 10.0), (39.5, 10.2), (39.6, 14.6), (35.6, 14.4)], "cinders", seed=13
    )
    grounds.lay_ground(
        p, f, [(13.4, -12.0), (18.4, -12.0), (18.6, -16.6), (13.0, -16.6)], "setts", seed=14
    )
    _textile_chimney(p, f, 33.0, 18.0, 36.0, 1.8, rng, ornate=True)
    _textile_shed(
        p, f, (-13.0, 0.0, -4.0, 12.0), 4.2, 2.1, 5, rng, windows=(1.3, 3.9, 9.1, 11.7), door=6.5
    )
    mill = (0.0, 30.0, 0.0, 13.0)
    lit, _ = _textile_mill_block(
        p, f, mill, floors, eaves, 3.0, rng, "segment", (13.75, 16.25, 26.25), 4
    )
    _textile_hoist(p, lit, 26.25, floors)
    _textile_doors(p, lit, 26.25, 2.2, 3.0)
    _textile_boiler_house(p, f, (30.0, 35.5, 10.0, 14.5), 5.0, 1.8, rng)
    _textile_coal(p, f, 37.4, 12.4, 1.5, rng)
    _textile_shade(p, f, (30.0, 35.5, 1.5, 10.0), 2.5)
    _textile_engine_house(p, f, (30.0, 35.5, 1.5, 10.0), 12.0, 2.4, rng, (1.7, 4.25, 6.8))
    _textile_water_tower(p, f, (12.7, 17.3, -3.0, 0.0), eaves + 4.6, floors, rng)
    for u, v in ((24.2, -2.8), (25.6, -3.2), (24.8, -4.4)):
        _textile_bale(p, f, u, v, 0.0)
    cloths = (
        (TEXTILE_INDIGO, -12.2, -8.8),
        (TEXTILE_MADDER, -8.6, -5.4),
        (TEXTILE_WELD, -5.2, -1.8),
    )
    _textile_tenter(p, f, -12.4, -1.6, -8.2, cloths, rng)
    _textile_cart(p, f, 19.0, -4.6, "bales", rng)
    _textile_cart(p, f, 6.0, -7.6, "cloth", rng)
    cloths = (
        (TEXTILE_GREEN_DYE, 20.2, 23.6),
        (TEXTILE_WELD, 23.8, 27.2),
        (TEXTILE_PUCE, 27.4, 30.8),
    )
    _textile_tenter(p, f, 20.0, 31.0, -13.6, cloths, rng)
    _textile_gate(p, f, 13.0, 18.6, -12.6, rng)
    for k, (u, v, woman) in enumerate(
        (
            (14.0, -4.6, True),
            (16.0, -4.0, False),
            (23.0, -6.0, True),
            (-6.0, -5.6, True),
            (11.4, -9.6, False),
        )
    ):
        _textile_hand(p, f, u, v, k, woman)
    return p.sprite()


def _textile_lamp(p: Painter, f: Frame, u: float, v: float) -> None:
    """A gas lamp 3.4 m tall on a fluted iron post, its lantern glowing warm."""
    _rod3(p, f, (u, v, 0), (u, v, 0.5), 0.28, TEXTILE_IRON)
    _rod3(p, f, (u, v, 0.5), (u, v, 3.0), 0.12, TEXTILE_IRON)
    _rod3(p, f, (u - 0.22, v + 0.22, 2.8), (u + 0.22, v - 0.22, 2.8), 0.07, TEXTILE_IRON)
    x, y = f.at(u, v, 3.0)
    m = M
    p.polygon(
        [
            (x - 0.2 * m, y),
            (x + 0.2 * m, y),
            (x + 0.28 * m, y - 0.6 * m),
            (x - 0.28 * m, y - 0.6 * m),
        ],
        (250, 214, 140),
    )
    _bar(p, (x, y), (x, y - 0.6 * m), 0.05 * m, TEXTILE_IRON)
    p.polygon(
        [(x - 0.36 * m, y - 0.6 * m), (x + 0.36 * m, y - 0.6 * m), (x, y - 0.9 * m)], TEXTILE_IRON
    )


def _textile_duck(p: Painter, f: Frame, u: float, v: float, z: float, white: bool) -> None:
    """A duck afloat at (u, v) on water `z` up, twice its size like every animal: a plump body,
    its tail cocked, a round head and a yellow bill, white or a brown mallard hen."""
    x, y = f.at(u, v, z)
    s = 0.55 * BEAST
    body = (240, 238, 230) if white else (128, 100, 70)
    p.blob(x - 0.5 * s, y - 0.3 * s, x + 0.5 * s, y + 0.12 * s, body)
    p.blob(x - 0.4 * s, y - 0.28 * s, x + 0.1 * s, y - 0.12 * s, shade(body, 1.08))
    p.polygon(
        [(x + 0.4 * s, y - 0.1 * s), (x + 0.68 * s, y - 0.38 * s), (x + 0.5 * s, y - 0.02 * s)],
        body,
    )
    p.blob(x - 0.62 * s, y - 0.62 * s, x - 0.3 * s, y - 0.3 * s, body if white else (52, 96, 64))
    p.polygon(
        [(x - 0.6 * s, y - 0.48 * s), (x - 0.86 * s, y - 0.42 * s), (x - 0.6 * s, y - 0.38 * s)],
        (232, 170, 50),
    )
    p.glaze(
        [
            (x - 0.7 * s, y + 0.1 * s),
            (x + 0.7 * s, y + 0.1 * s),
            (x + 0.5 * s, y + 0.22 * s),
            (x - 0.5 * s, y + 0.22 * s),
        ],
        (230, 236, 240),
        0.35,
    )


def _textile_lodge(p: Painter, f: Frame, ground: Ground, rng: random.Random) -> None:
    """The mill lodge, the pond that cools the engine's water: a basin edged with a coping of
    dressed gritstone, its still water dark green and catching the sky, ripples on it and ducks
    afloat."""
    u0, u1, v0, v1 = ground
    rim, z = 0.6, 0.35
    _hall(p, f, ground, 0, z, TEXTILE_DRESSING, TEXTILE_DRESSING)
    a0, a1, b0, b1 = u0 + rim, u1 - rim, v0 + rim, v1 - rim
    water = 0.05
    inner = shade(TEXTILE_STONE, 0.7)
    p.polygon([f.at(a0, b1, z), f.at(a1, b1, z), f.at(a1, b1, water), f.at(a0, b1, water)], inner)
    p.polygon(
        [f.at(a0, b0, z), f.at(a0, b1, z), f.at(a0, b1, water), f.at(a0, b0, water)],
        shade(inner, 0.85),
    )
    pond = [f.at(a0, b0, water), f.at(a1, b0, water), f.at(a1, b1, water), f.at(a0, b1, water)]
    p.polygon(pond, (52, 78, 80))
    p.glaze(
        [
            f.at(a0, b1, water),
            f.at(a1, b1, water),
            f.at(a1, b1 - 1.6, water),
            f.at(a0, b1 - 1.6, water),
        ],
        (20, 34, 30),
        0.35,
    )
    for _ in range(9):
        u, v = rng.uniform(a0 + 0.6, a1 - 1.6), rng.uniform(b0 + 0.4, b1 - 0.6)
        _rod3(p, f, (u, v, water), (u + rng.uniform(0.8, 1.6), v, water), 0.06, (150, 176, 182))
    sky = [f.at(a0 + 0.8, b0 + 0.6, water), f.at(a0 + 4.0, b0 + 0.6, water)]
    sky += [f.at(a0 + 3.0, b1 - 1.0, water), f.at(a0 + 0.8, b1 - 1.0, water)]
    p.glaze(sky, (196, 214, 222), 0.25)
    for k, (u, v) in enumerate(((a0 + 4.5, b0 + 2.4), (a0 + 5.6, b0 + 3.4), (a1 - 2.0, b0 + 1.6))):
        _textile_duck(p, f, u, v, water, k != 1)


def _textile_steam(p: Painter, x: float, y: float, puffs: int) -> None:
    """White steam curling up from (x, y), thinner than smoke and soon gone."""
    for i in range(puffs):
        r = (0.5 + 0.3 * i) * M
        cx = x + (0.2 * i + 0.1 * i * i) * M
        cy = y - (0.6 + 1.0 * i) * M
        p.soft([(cx - r, cy - r, cx + r, cy + r)], (244, 244, 246), 0.75 - 0.16 * i, 0.45)


def _textile_vat(p: Painter, f: Frame, u: float, v: float, dye: RGB) -> None:
    """A dyer's tub of oak staves on the ground at (u, v), bound with iron hoops and full to the
    brim with dye."""
    _cylinder(p, f, (u, v, 0), (u, v, 0.95), 0.62, TEXTILE_TIMBER, cap=dye, steps=12, gloss=0.08)
    for z in (0.2, 0.7):
        _textile_band(p, f, (u, v), z, z + 0.08, 0.64, TEXTILE_IRON, steps=12)
    x, y = f.at(u, v, 0.95)
    q = 0.25 * M
    p.blob(x - q * 1.6, y - q * 0.5, x - q * 0.2, y + q * 0.1, shade(dye, 1.35))


def _textile_dye_house(p: Painter, f: Frame, ground: Ground, rng: random.Random) -> None:
    """The dye house: a long low block of gritstone under slate with a louvred lantern along its
    ridge breathing steam from the boiling vats inside, and tubs of indigo, madder and weld
    standing at its door."""
    u0, u1, v0, v1 = ground
    long, deep = u1 - u0, v1 - v0
    high, rise = 4.6, 2.0
    _textile_roof(p, f, ground, high, rise, "back", rng)
    lit, side = _hall(p, f, ground, 0, high, TEXTILE_STONE)
    for face, wide in ((lit, long), (side, deep)):
        _textile_dressed(p, face, wide, high, rng, 0.4, soot=1.3)
        _textile_cornice(p, f, face, wide, high)
    for s in (1.2, long - 1.2):
        _textile_window(p, lit, s, 1.2, high - 0.8, 1.0, "segment", rows=3)
    _textile_doors(p, lit, long / 2, 2.0, 3.0)
    _textile_window(p, side, deep / 2, 1.2, high - 0.8, 1.0, "segment", rows=3)
    _textile_roof(p, f, ground, high, rise, "front", rng)
    _textile_gable(p, side, deep, high, rise, rng)
    vm, ridge = (v0 + v1) / 2, high + rise
    lantern = (u0 + 1.2, u1 - 1.4, vm - 0.55, vm + 0.55)
    lit, _ = _hall(p, f, lantern, ridge - 0.4, ridge + 0.8, TEXTILE_TIMBER)
    for z in np.arange(ridge - 0.25, ridge + 0.7, 0.18):
        _rod(
            p,
            lit,
            (0.05, z),
            (lantern[1] - lantern[0] - 0.05, z),
            0.07,
            shade(TEXTILE_TIMBER, 0.55),
        )
    cover = (lantern[0] - 0.2, lantern[1], vm - 0.8, vm + 0.8)
    _textile_roof(p, f, cover, ridge + 0.8, 0.5, "front", rng)
    for t in (0.25, 0.65):
        x, y = f.at(lantern[0] + (lantern[1] - lantern[0]) * t, vm, ridge + 1.2)
        _textile_steam(p, x, y, 3)
    vats = ((TEXTILE_INDIGO, 0.8), (TEXTILE_MADDER, 2.3), (TEXTILE_WELD, long - 1.0))
    for k, (dye, du) in enumerate(vats):
        _textile_vat(p, f, u0 + du, v0 - 1.1 - 0.3 * (k % 2), dye)


def _textile_time_office(p: Painter, f: Frame, ground: Ground, rng: random.Random) -> None:
    """The time office at the mill gate, where the hands are counted in: a little Italianate
    lodge of two storeys under a hipped roof of slate, its door to the way in."""
    floors = (0.5, 3.4)
    _textile_mill_block(p, f, ground, floors, 6.4, 1.6, rng, "round", italian=True, doors=(3.75,))
    _textile_doors(p, Face(f, ground[0], ground[2], True), 3.75, 1.4, 2.6, rise=0.7)


def mega_textile_mill() -> Sprite:
    """A palace of industry like Saltaire filling its cell: an Italianate mill of six storeys of
    gritstone, long rows of round-headed windows over a channelled ground floor, a bracketed
    cornice and low hipped roofs, pavilions raised a storey at its ends and twin towers with
    belvederes of open arches over its grand door; its engine house and the mill lodge before
    it with ducks on the water; a campanile for a chimney; two long ranges of weaving sheds
    under sawtooths of slate and glass either side of the way in; a forecourt of flagstones
    lit by gas lamps; carts of cotton bales and of cloth; the hands about; a tenter field of
    indigo, madder and weld cloth beside the dye house, its lantern steaming over tubs of dye;
    and the time office by the way in."""
    rng = random.Random(1853)
    p, f = _textile_frame(74, 80, (37, 58), (0.0, 0.0))
    floors = (0.8, 4.1, 7.4, 10.7, 14.0, 17.3)
    eaves = 20.6
    court = [(-9.5, 12.0), (7.5, 12.0), (7.5, 1.5), (-9.5, 1.5)]
    grounds.lay_ground(p, f, court, "flagstones", kerb=True, seed=21)
    yard = [(7.5, 12.0), (15.5, 12.0), (15.5, 13.5), (19.8, 13.5), (20.2, 9.0), (19.4, 4.0)]
    yard += [(7.5, 1.5)]
    grounds.lay_ground(p, f, yard, "setts", seed=22)
    road = [(-3.0, 1.5), (1.5, 1.5), (1.9, -29.0), (-3.4, -29.0)]
    grounds.lay_ground(p, f, road, "setts", seed=23)
    for k, patch in enumerate(
        (
            [(-16.0, -14.4), (-12.0, -14.6), (-11.6, -16.4), (-15.8, -16.2)],
            [(8.0, -20.6), (12.0, -20.8), (12.4, -22.8), (8.2, -22.6)],
        )
    ):
        grounds.lay_ground(p, f, patch, "earth", seed=24 + k)
    _textile_campanile(p, f, -21.0, 18.0, 2.2, 44.0, rng)
    pavilion = (*floors, eaves)
    high = eaves + 3.3
    west = (-17.0, -12.0, 12.0, 24.0)
    _textile_mill_block(p, f, west, pavilion, high, 2.6, rng, "round", italian=True)
    middle = (-12.0, 10.5, 12.0, 24.0)
    _textile_mill_block(
        p, f, middle, floors, eaves, 2.2, rng, "round", (6.25, 16.25), 3, True, (11.25,), True
    )
    _textile_hipped(p, f, west, high, 2.6, "front", rng)
    _textile_mill_block(
        p, f, (10.5, 15.5, 12.0, 24.0), pavilion, high, 2.6, rng, "round", italian=True
    )
    _textile_shade(p, f, (15.5, 19.5, 13.5, 20.0), 0.8)
    _textile_engine_house(p, f, (15.5, 19.5, 13.5, 20.0), 13.6, 2.4, rng, (1.6, 4.9))
    _textile_coal(p, f, 21.0, 11.6, 1.3, rng)
    _textile_lodge(p, f, (20.5, 29.0, 0.5, 8.5), rng)
    _textile_shed(
        p,
        f,
        (-27.5, -10.0, -10.0, 8.5),
        4.4,
        2.1,
        7,
        rng,
        windows=(1.3, 3.9, 9.6, 12.4, 15.0),
        door=6.8,
    )
    lit = Face(f, 0.0, 12.0, True)
    _textile_doors(p, lit, -0.75, 3.0, 4.6, rise=1.5)
    for ground in ((-7.9, -3.6, 9.4, 12.0), (2.1, 6.4, 9.4, 12.0)):
        _textile_belvedere(p, f, ground, eaves + 6.0, floors, rng)
    for u, v in ((-9.0, 11.0), (7.0, 11.0), (-9.0, 2.0), (7.0, 2.0)):
        _textile_lamp(p, f, u, v)
    for u, v in ((12.0, 10.4), (13.4, 10.0), (12.6, 8.8)):
        _textile_bale(p, f, u, v, 0.0)
    _textile_cart(p, f, -8.4, 5.6, "cloth", rng)
    _textile_cart(p, f, 8.4, 6.0, "bales", rng)
    hands = (
        (-2.0, 8.2, True),
        (-1.0, 7.4, True),
        (1.2, 8.6, False),
        (-5.8, 3.6, True),
        (3.4, 3.8, False),
        (15.6, 6.4, True),
    )
    for k, (u, v, woman) in enumerate(hands):
        _textile_hand(p, f, u, v, k, woman)
    _textile_shed(
        p, f, (4.0, 18.0, -14.0, -0.5), 4.4, 2.1, 5, rng, windows=(1.3, 4.1, 9.7, 12.5), door=6.9
    )
    rows = (
        (-21.0, -9.0, -13.5, (TEXTILE_INDIGO, TEXTILE_WELD, TEXTILE_MADDER)),
        (-18.0, -9.0, -16.8, (TEXTILE_PUCE, TEXTILE_INDIGO)),
        (4.0, 16.0, -19.6, (TEXTILE_WELD, TEXTILE_GREEN_DYE, TEXTILE_INDIGO)),
        (5.0, 14.0, -23.0, (TEXTILE_MADDER, TEXTILE_WELD)),
    )
    for u0, u1, v, dyes in rows:
        step = (u1 - u0) / len(dyes)
        cloths = tuple(
            (c, u0 + k * step + 0.2, u0 + (k + 1) * step - 0.1) for k, c in enumerate(dyes)
        )
        _textile_tenter(p, f, u0, u1, v, cloths, rng)
    for k, (u, v, woman) in enumerate(
        ((-0.8, -10.0, False), (-14.0, -15.2, True), (9.0, -21.4, True), (10.2, -22.0, True))
    ):
        _textile_hand(p, f, u, v, k + 2, woman)
    _textile_dye_house(p, f, (18.0, 24.0, -21.0, -14.8), rng)
    _textile_time_office(p, f, (-10.2, -4.6, -26.0, -21.4), rng)
    _textile_hand(p, f, 17.4, -22.8, 5, False)
    return p.sprite()
