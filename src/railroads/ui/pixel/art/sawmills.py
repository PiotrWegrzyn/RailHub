"""The sawmill: a steam sawmill of about 1850 on a model railway, modelled in metres round its
anchor so it can lie on either half of its cell or stand turned beside track
(railroads.ui.pixel.art.half_works).

The work runs along it in one line. Logs wait on a rollway at one end, two hands rolling the next
one up to a long mill of weathered boards open along its front; inside, the carriage takes it
into a big circular saw, and the boards run out on rollers through the gable onto a tramway lorry
and from there to the stacks drying in the yard. The saw stands in the open under the roof, bright
steel between bark and fresh timber, and an old blade of it hangs in the gable."""

import math
import random
from collections.abc import Callable
from itertools import pairwise

import numpy as np

from railroads.ui.pixel.art.arms_and_rails import (
    _block,
    _cylinder,
    _dot,
    _face,
    _flat,
    _rod3,
    _round,
    _seen_through,
    _straight,
    _tone,
    _towards,
)
from railroads.ui.pixel.art.furs_and_cocoa import _cast, _gable_roof, _oval_glaze
from railroads.ui.pixel.art.half_works import Ground, in_depth, lay_yard, site
from railroads.ui.pixel.art.homes import (
    FIELDSTONE,
    SHADED,
    Face,
    Frame,
    Slope,
    Wall,
    _band,
    _casement,
    _hall,
    _pane,
    _rod,
    _rubble,
    _shadow,
    _strip,
    _verge_shadow,
)
from railroads.ui.pixel.art.mines import CAMP_SHIRTS, _camp_hand, _camp_log
from railroads.ui.pixel.art.painter import RGB, Painter, Point, Sprite, shade
from railroads.ui.pixel.art.parts import METRE, _bar

M = METRE

BOARD: RGB = (146, 112, 78)
SHAKE: RGB = (152, 125, 96)
POST: RGB = (122, 92, 64)
BEAM: RGB = (104, 78, 54)
FRESH: RGB = (236, 208, 154)
HONEY: RGB = (216, 182, 128)
SILVERED: RGB = (182, 170, 150)
GAP: RGB = (66, 50, 38)
# The bark of the logs waiting in the yard: red and brown pine, grey spruce and dark larch.
RED_BARK: RGB = (158, 100, 64)
BROWN_BARK: RGB = (134, 92, 62)
GREY_BARK: RGB = (126, 114, 96)
DARK_BARK: RGB = (94, 72, 54)
BARKS = (RED_BARK, GREY_BARK, BROWN_BARK, DARK_BARK)
SAWDUST: RGB = (234, 206, 150)
STEEL: RGB = (206, 212, 220)
IRON: RGB = (56, 55, 60)
STACK: RGB = (66, 62, 62)
TIN: RGB = (146, 78, 60)
TRIM: RGB = (232, 226, 208)
GREEN: RGB = (62, 98, 66)
RED: RGB = (176, 54, 42)
FIRE: RGB = (250, 160, 64)
FLOOR_LIT: RGB = (186, 154, 112)
FLOOR_DARK: RGB = (70, 54, 42)

# The mill: the ground it stands on (u0, u1, v0, v1), how high its saw floor, its eaves and its
# ridge over them stand, where along u its front stands open between posts and where back along v
# its gable does, and how high both openings are, all in metres.
MILL: Ground = (-11.5, 9.5, 1.6, 10.0)
FLOOR, EAVE, RISE = 0.9, 5.8, 2.9
POSTS = (-9.3, -5.3, -1.4, 3.0, 6.7)
DOOR = (1.95, 5.2)
LINTEL = 5.0
# The line the logs, the saw, the boards and the tramway lie along, and the saw: where its blade
# turns (u, v), how big it is and how high its arbor is over the saw floor.
LINE = 3.5
SAW = (0.0, 2.95)
BLADE, ARBOR = 1.6, 1.0
BOILER: Ground = (-17.0, -11.5, 3.6, 9.4)

# Which ways across and up a wheel standing along u lies in (arms_and_rails._round).
UPRIGHT = (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)


def _planked(p: Painter, wall: Wall, z0: float, colour: RGB, rng: random.Random) -> None:
    """Upright boards over a wall from `z0` up to its top, under a roof up to its slopes: each
    sawn to its own width and weathered to its own shade, dark in the joints between them."""
    face, half = wall.face, wall.width / 2
    s = 0.0
    while s < wall.width - 0.05:
        e = min(s + rng.uniform(0.26, 0.4), wall.width)
        top = [(e, wall.top(e)), (s, wall.top(s))]
        if wall.apex is not None and s < half < e:
            top.insert(1, (half, wall.apex))
        tone = face.tone(colour, rng.uniform(0.88, 1.08))
        p.polygon([face.at(x, z) for x, z in ((s, z0), (e, z0), *top)], tone)
        if s:
            _rod(p, face, (s, z0), (s, wall.top(s)), 0.05, shade(colour, 0.66))
        s = e


def _shakes(p: Painter, f: Frame, slope: Slope, colour: RGB, rng: random.Random) -> None:
    """A plane of roof in split shakes: each of its own width and shade of silver and brown, the
    odd one new and still pale, every course casting a thin shadow on the one under it."""
    deepest = max(b for _, b in slope.top)
    _strip(p, f, slope, 0, slope.length, shade(colour, 0.8))
    step = 0.44 / math.hypot(1, slope.pitch)
    rows = math.ceil(deepest / step)
    for row in range(rows):
        b0, b1 = row * step, min((row + 1) * step, deepest)
        lo, hi = slope.span(b1)
        a = lo
        while a < hi - 0.01:
            e = min(a + rng.uniform(0.28, 0.6), hi)
            pick = rng.random()
            tint = shade(colour, rng.uniform(0.87, 1.08))
            if pick < 0.025:
                tint = shade(HONEY, rng.uniform(0.84, 0.94) * (colour[0] / SHAKE[0]))
            elif pick < 0.08:
                tint = shade(colour, 0.76)
            corners = ((a, b0), (e, b0), (e, b1), (a, b1))
            p.polygon([f.spot(slope.spot(*c)) for c in corners], tint)
            a = e
        start, end = f.spot(slope.spot(lo, b0)), f.spot(slope.spot(hi, b0))
        _bar(p, start, end, 0.07 * M, shade(colour, 0.7))


def _shake_roof(
    p: Painter,
    f: Frame,
    long: float,
    deep: float,
    high: float,
    rise: float,
    rng: random.Random,
    gable: Callable[[Wall], None],
    eave: float = 0.6,
    verge: float = 0.3,
) -> None:
    """A gable roof of shakes over a block `long` by `deep` with walls `high`, its ridge `rise`
    over them running along the lit wall, its gable dressed by `gable`, with a board along its
    eave, up its verge and over its ridge."""
    k = rise / (deep / 2)
    ze, zt = high - eave * k, high + rise
    run, reach = long + 2 * verge, deep / 2 + eave
    top = ((0.0, reach), (run, reach))
    front = Slope((-verge, -eave, ze), (1, 0), (0, 1), k, run, top)
    back = Slope((long + verge, deep + eave, ze), (-1, 0), (0, -1), k, run, top)
    _shakes(p, f, back, shade(SHAKE, 0.62), rng)
    wall = Wall(Face(f, long, 0, False), deep, high, zt)
    gable(wall)
    _verge_shadow(p, wall)
    _strip(p, f, back, 0, verge, shade(SHAKE, 0.58))
    _shakes(p, f, front, SHAKE, rng)
    ridge = [front.spot(0, reach), front.spot(run, reach)]
    _rod3(p, f, *((u, v - 0.2, z - 0.14) for u, v, z in ridge), 0.1, shade(SHAKE, 0.6))
    _rod3(p, f, *ridge, 0.36, shade(SHAKE, 0.92))
    _rod3(p, f, *((u, v, z + 0.1) for u, v, z in ridge), 0.12, shade(SHAKE, 1.2))
    verge_at = long + verge
    edge = [(verge_at, -eave, ze), (verge_at, deep / 2, zt), (verge_at, deep + eave, ze)]
    _band(p, f, edge, 0.3, shade(BOARD, SHADED * 1.12))
    _band(p, f, [front.spot(0, 0), front.spot(run, 0)], 0.26, shade(BOARD, 1.1))


def _blade(p: Painter, face: Face, s: float, z: float, r: float, low: float, steel: RGB) -> None:
    """A circular saw `r` metres round in the plane of `face`, its arbor at `s` along it and `z`
    up, shown from `low` up: a plate of steel ground bright in two sheens across it, its rim cut
    into raked teeth, and the dark collar of its arbor."""

    def at(share: float, degrees: float) -> Point:
        a = math.radians(degrees)
        return face.at(s + share * r * math.cos(a), max(low, z + share * r * math.sin(a)), 0.02)

    def ring(share: float, a0: float = 0, a1: float = 360, count: int = 40) -> list[Point]:
        return [at(share, a) for a in np.linspace(a0, a1, count)]

    teeth = 34
    step = 360 / teeth
    rim = [at(g, k * step + d) for k in range(teeth) for d, g in ((0, 1.09), (step * 0.72, 0.93))]
    p.polygon(rim, face.tone(steel, 0.8))
    p.polygon(ring(0.93), face.tone(steel, 0.98))
    for a0, a1, k in ((96, 158, 1.2), (276, 338, 1.1), (28, 74, 0.86), (200, 250, 0.86)):
        p.polygon([at(0, 0), *ring(0.9, a0, a1, 10)], face.tone(steel, k))
    p.polygon(ring(0.22, count=14), face.tone(IRON, 1.2))
    p.polygon(ring(0.09, count=8), face.tone(steel, 0.9))


def _saw_floor(p: Painter, f: Frame) -> None:
    """The saw floor under the mill's roof: planks in the day at its open front and gable, going
    dark towards its back, and dust drifted over them round the saw."""
    u0, u1, v0, v1 = MILL

    def strip(a0: float, a1: float, b0: float, b1: float, colour: RGB) -> None:
        corners = ((a0, b0), (a1, b0), (a1, b1), (a0, b1))
        p.polygon([f.at(u, v, FLOOR) for u, v in corners], colour)

    def mixed(t: float) -> RGB:
        r, g, b = (round(d + (lit - d) * t) for d, lit in zip(FLOOR_DARK, FLOOR_LIT, strict=True))
        return r, g, b

    strip(u0, u1, v0, v1, FLOOR_DARK)
    for k in range(9):
        strip(u0, u1, v0 + 0.3 * k, v0 + 0.3 * (k + 1), mixed((1 - k / 9) ** 1.4))
    for k in reversed(range(8)):
        strip(u1 - 0.6 * (k + 1), u1 - 0.6 * k, *DOOR, mixed((1 - k / 8) ** 1.2))
    for v in np.arange(v0 + 0.4, v1, 0.4):
        _rod3(p, f, (u0, v, FLOOR), (u1, v, FLOOR), 0.04, (74, 58, 46))
    x, y = f.at(0.4, 2.0, FLOOR)
    p.soft([(x - 2.0 * M, y - 0.4 * M, x + 2.0 * M, y + 0.9 * M)], SAWDUST, 0.8, 0.3)


def _cant(
    p: Painter, f: Frame, u0: float, u1: float, v: float, z: float, r: float, rng: random.Random
) -> None:
    """A log `r` metres round lying along u at `v`, its underside `z` up, its first slab off: bark
    over its back and the pale sawn face it shows the saw."""
    _camp_log(p, f, (u0, v), (u1, v), z, r, rng, RED_BARK)
    out = 0.6 * r
    half = math.sqrt(r * r - out * out)
    face = Face(f, u0, v - out, True)
    mid = z + r
    _pane(p, face, 0, u1 - u0, mid - half, mid + half, FRESH)
    for t, tone in ((-0.55, 0.86), (-0.15, 0.92), (0.3, 0.9)):
        _rod(
            p,
            face,
            (0.2, mid + t * half),
            (u1 - u0 - 0.2, mid + (t + 0.06) * half),
            0.04,
            shade(FRESH, tone),
        )


def _saw_line(p: Painter, f: Frame, rng: random.Random) -> None:
    """What stands on the saw floor, from its back to its front: the frame and belt of the saw,
    the carriage on its rails with a log dogged on it and the setter riding it, the saw biting
    into the log, the board it has just sawn off running out on its rollers, the sawyer at his
    lever and the off-bearer with his hands on the board."""
    su, sv = SAW
    z = FLOOR
    for u, v in ((-7.8, 7.4), (4.4, 7.0)):
        _block(p, f, _straight(u, v, z), (0, 2.6), (0, 1.1), (0, 0.9), (92, 72, 54), (120, 96, 70))
    belt = [(su + 1.0, 4.2, z + 1.0), (su + 1.5, 4.2, z + 1.0)]
    belt += [(su + 1.5, 8.2, z + 5.4), (su + 1.0, 8.2, z + 5.4)]
    _flat(p, f, belt, (42, 34, 30))
    _block(p, f, _straight(su - 0.8, 4.9, z), (0, 2.9), (0, 1.5), (0, 0.9), (84, 64, 48))
    for v in (LINE - 0.5, LINE + 0.5):
        _rod3(p, f, (-11.2, v, z + 0.05), (4.0, v, z + 0.05), 0.1, (136, 134, 138))
    carriage = _straight(-8.6, LINE, z)
    for a in (0.7, 3.8, 6.8):
        _flat(p, f, _round(carriage(a, 0.6, 0.22), *UPRIGHT, 0.2, 10), IRON)
    _block(p, f, carriage, (0, 7.6), (-0.6, 0.6), (0.24, 0.5), GREEN, shade(GREEN, 1.2))
    for a in (0.9, 3.4, 5.9):
        _block(p, f, carriage, (a, a + 0.34), (-0.85, -0.5), (0.5, 2.0), IRON, None)
    _cant(p, f, -9.4, su - 0.7, LINE, z + 0.5, 0.62, rng)
    for a in (1.07, 3.57, 6.07):
        _rod3(
            p,
            f,
            (-8.6 + a, LINE + 0.5, z + 1.85),
            (-8.6 + a, LINE - 0.05, z + 1.7),
            0.12,
            IRON,
        )
    for v in (LINE - 0.95, LINE + 0.95):
        _rod3(p, f, (2.0, v, z + 0.5), (MILL[1], v, z + 0.5), 0.16, BEAM)
    for u in np.arange(2.2, MILL[1], 0.8):
        _cylinder(
            p,
            f,
            (u, LINE + 0.9, z + 0.55),
            (u, LINE - 0.9, z + 0.55),
            0.13,
            (116, 112, 112),
            steps=8,
        )
    sawn = _straight(2.3, LINE, z)
    _block(p, f, sawn, (0, 6.6), (0.05, 0.75), (0.68, 0.86), FRESH, shade(FRESH, 1.06), 0.8)
    _blade(p, Face(f, su, sv, True), 0, z + ARBOR, BLADE, z + 0.03, STEEL)
    x, y = f.at(su - BLADE - 0.1, sv - 0.2, z + 0.25)
    p.soft([(x - 1.0 * M, y - 0.45 * M, x + 0.6 * M, y + 0.25 * M)], SAWDUST, 0.9, 0.15)
    _camp_hand(p, *f.at(-6.4, 2.2, z), CAMP_SHIRTS[1], "saw", 1)
    _rod3(p, f, (3.1, 2.15, z), (2.75, 2.15, z + 1.2), 0.09, IRON)
    _camp_hand(p, *f.at(3.8, 2.1, z), CAMP_SHIRTS[4], "saw", -1)
    _camp_hand(p, *f.at(5.6, 2.05, z), CAMP_SHIRTS[0], "saw", 1)


def _mill(p: Painter, f: Frame, rng: random.Random) -> None:
    """The mill: a long shed of weathered upright boards on a footing of fieldstones under a roof
    of shakes, its front open between posts and knee braces on the saw and its crew, its gable on
    the rollers the boards run out on, a louvred lantern along its ridge to let out the dust and
    barrels of water on it against fire, and an old saw blade hung up in its gable."""
    u0, u1, v0, v1 = MILL
    long, deep = u1 - u0, v1 - v0
    _cast(p, f, (u0, u1, v0, v1), EAVE + RISE * 0.6)
    g = f.moved(u0, v0)
    lit, end = _hall(p, f, MILL, 0, EAVE, BOARD)
    for face, width in ((lit, long), (end, deep)):
        _pane(p, face, 0, width, 0, FLOOR, shade(FIELDSTONE, 0.68))
        _rubble(p, Wall(face, width, FLOOR), 0, FLOOR, rng)
        _planked(p, Wall(face, width, EAVE), FLOOR, BOARD, rng)
        _shadow(p, face, 0, width, FLOOR, FLOOR + 0.5, 0.12)
    _footing(p, f, u0, u1, v0)
    front = (POSTS[0], v0), (POSTS[-1], v0)
    side = (u1, DOOR[0]), (u1, DOOR[1])
    for a, b in (front, side):
        opening = [f.at(*a, FLOOR), f.at(*b, FLOOR), f.at(*b, LINTEL), f.at(*a, LINTEL)]
        with _seen_through(p, opening):
            _saw_floor(p, f)
            _saw_line(p, f, random.Random(3))
    s0, s1 = POSTS[0] - u0, POSTS[-1] - u0
    _shadow(p, lit, s0, s1, LINTEL - 0.5, LINTEL, 0.35)
    _rod(p, lit, (0, FLOOR), (long, FLOOR), 0.26, BEAM, 0.04)
    _rod(p, lit, (0, FLOOR + 0.1), (long, FLOOR + 0.1), 0.07, shade(BEAM, 1.4), 0.04)
    _rod(p, end, (0, FLOOR), (deep, FLOOR), 0.26, BEAM, 0.04)
    _rod(p, lit, (s0, LINTEL), (s1, LINTEL), 0.3, shade(POST, 0.95), 0.05)
    for s in (q - u0 for q in POSTS):
        for d in (-0.95, 0.95):
            if s0 - 0.1 <= s + d <= s1 + 0.1:
                _rod(
                    p, lit, (s + d, LINTEL - 0.05), (s, LINTEL - 1.0), 0.17, shade(POST, 0.9), 0.05
                )
        _rod(p, lit, (s, FLOOR), (s, LINTEL + 0.1), 0.34, POST, 0.06)
        _rod(p, lit, (s - 0.1, FLOOR), (s - 0.1, LINTEL + 0.1), 0.08, shade(POST, 1.3), 0.07)
    if _dot((0.0, -1.0, 0.0), _towards()) > 0.01:
        _casement(p, lit, long - 1.4, 2.5, 3.9, 1.15, BOARD, TRIM)
        for s in (long - 2.1, long - 1.4, long - 0.7):
            _pane(p, lit, s - 0.17, s + 0.17, 1.45, 1.85, RED, o=0.14)
            _rod(p, lit, (s - 0.17, 1.85), (s + 0.17, 1.85), 0.06, shade(RED, 1.35), 0.15)
    d0, d1 = DOOR[0] - v0, DOOR[1] - v0
    for s in (d0, d1):
        _rod(p, end, (s, FLOOR), (s, LINTEL + 0.1), 0.26, shade(POST, 1.1), 0.05)
    _rod(p, end, (d0 - 0.1, LINTEL), (d1 + 2.6, LINTEL), 0.26, shade(POST, 1.1), 0.05)
    _pane(p, end, d1 + 0.25, d1 + 2.45, FLOOR + 0.15, LINTEL - 0.1, GREEN, o=0.14)
    for s in (d1 + 0.25, d1 + 2.45):
        _rod(p, end, (s, FLOOR + 0.15), (s, LINTEL - 0.1), 0.14, shade(GREEN, 1.35), 0.15)
    for a, b in (
        ((d1 + 0.25, FLOOR + 0.25), (d1 + 2.45, LINTEL - 0.2)),
        ((d1 + 0.25, LINTEL - 0.2), (d1 + 2.45, LINTEL - 0.2)),
        ((d1 + 0.25, FLOOR + 0.25), (d1 + 2.45, FLOOR + 0.25)),
    ):
        _rod(p, end, a, b, 0.14, shade(GREEN, 1.35), 0.15)

    def gable(wall: Wall) -> None:
        _planked(p, wall, wall.base, BOARD, rng)
        _blade(p, wall.face, deep / 2, EAVE + 0.4, 1.0, 0, shade(STEEL, 1.06))

    _shadow(p, lit, 0, long, EAVE - 0.9, EAVE, 0.2)
    _shake_roof(p, g, long, deep, EAVE, RISE, rng, gable)
    _lantern(p, g, 7.0, 14.2, deep, rng)


def _lantern(p: Painter, g: Frame, a0: float, a1: float, deep: float, rng: random.Random) -> None:
    """A louvred lantern along the ridge of the mill from `a0` to `a1` along it, under a little
    roof of shakes of its own, and barrels of water stood along the ridge beside it."""
    zt = EAVE + RISE
    half = 0.95
    for s in (a0 - 3.6, a0 - 2.4, a0 - 1.2):
        _barrel(p, g, s, deep / 2, zt - 0.05)
    h = g.moved(a0, deep / 2 - half)
    foot = zt - half * RISE / (deep / 2)
    top = zt + 0.95
    lit, end = _hall(p, h, (0, a1 - a0, 0, 2 * half), foot, top, BOARD)
    for wall, width in ((lit, a1 - a0), (end, 2 * half)):
        for z in np.arange(foot + 0.45, top - 0.1, 0.26):
            _rod(p, wall, (0.12, z), (width - 0.12, z), 0.13, shade(BOARD, 0.5))
        for s in np.linspace(0.08, width - 0.08, 5 if wall.lit else 3):
            _rod(p, wall, (s, foot), (s, top), 0.16, shade(BOARD, 1.12))

    def gable(wall: Wall) -> None:
        _planked(p, wall, wall.base, BOARD, rng)

    _shake_roof(p, h, a1 - a0, 2 * half, top, 0.75, rng, gable, eave=0.35)
    for s in (a1 + 1.2, a1 + 2.4, a1 + 3.6):
        _barrel(p, g, s, deep / 2, zt - 0.05)


def _barrel(p: Painter, f: Frame, u: float, v: float, z: float) -> None:
    """A water barrel a metre tall stood at (u, v) on `z`, hooped in iron, water in its top."""
    wood = (164, 114, 70)
    staves = ((0, 0.3, 0.3, 0.37), (0.3, 0.7, 0.37, 0.37), (0.7, 1.0, 0.37, 0.3))
    for z0, z1, r0, r1 in staves:
        _cylinder(p, f, (u, v, z + z0), (u, v, z + z1), r0, wood, r1=r1, steps=12, cap=(70, 84, 92))
        if z1 < 1.0:
            _cylinder(p, f, (u, v, z + z1 - 0.1), (u, v, z + z1), 0.38, IRON, steps=12, cap=wood)


def _footing(p: Painter, f: Frame, u0: float, u1: float, v: float) -> None:
    """The damp shade on the ground along the foot of a lit wall from `u0` to `u1` at `v`."""
    for out, alpha in ((0.35, 0.22), (0.8, 0.16)):
        corners = ((u0, v), (u1, v), (u1, v - out), (u0, v - out))
        p.glaze([f.at(*corner) for corner in corners], (34, 28, 20), alpha)


def _slabs(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """The round slabs the saw takes off each log first, bark on their backs, stacked along u at
    (u, v) to burn under the boiler."""
    for row in range(5):
        for k in range(3):
            bark = shade(BARKS[(row + k) % len(BARKS)], rng.uniform(0.95, 1.1))
            at = _straight(u + rng.uniform(-0.1, 0.1), v + 0.9 - 0.42 * k, 0.21 * row)
            _block(p, f, at, (0, 2.6), (0, 0.4), (0, 0.2), bark, shade(bark, 1.1), 0.7)
            end = Face(f, at(2.6, 0.4, 0)[0], at(0, 0.4, 0)[1], False)
            _pane(p, end, 0.02, 0.38, 0.21 * row + 0.02, 0.21 * row + 0.18, HONEY, k=1.15)


def _boiler_house(p: Painter, f: Frame, rng: random.Random) -> None:
    """The boiler house against the end of the mill: fieldstone under a roof of dull red tin, the
    fire glowing through its arched door, slabs off the logs stacked by it to burn."""
    u0, u1, v0, v1 = BOILER
    long, deep, high = u1 - u0, v1 - v0, 3.9
    _cast(p, f, BOILER, high)
    lit, side = _hall(p, f, BOILER, 0, high, shade(FIELDSTONE, 0.72))
    for face, width in ((lit, long), (side, deep)):
        _rubble(p, Wall(face, width, high), 0, high, rng)
    door, half, spring = 2.85, 0.85, 2.0
    for grow, colour in ((0.3, shade(FIELDSTONE, 1.25)), (0.0, (44, 34, 32))):
        w = half + grow
        arch = [
            (door + w * math.cos(a), spring + w * math.sin(a)) for a in np.linspace(0, 3.14, 12)
        ]
        outline = [(door + w, 0.0), *arch, (door - w, 0.0)]
        p.polygon([lit.at(s, z) for s, z in outline], lit.tone(colour))
    _pane(p, lit, door - 0.65, door + 0.65, 0.5, 2.0, (78, 70, 70))
    _pane(p, lit, door - 0.42, door + 0.42, 0.65, 1.4, FIRE)
    _pane(p, lit, door - 0.24, door + 0.24, 0.8, 1.2, (255, 232, 156))
    x, y = lit.at(door, 1.0)
    p.soft([(x - 1.1 * M, y - 1.0 * M, x + 1.1 * M, y + 1.2 * M)], (255, 150, 60), 0.35, 0.4)
    _casement(p, lit, 0.95, 1.6, 2.9, 0.85, FIELDSTONE, TRIM)
    _footing(p, f, u0, u1, v0)
    _gable_roof(
        p,
        f.moved(u0, v0),
        long,
        deep,
        high,
        2.1,
        TIN,
        "seam",
        FIELDSTONE,
        rng,
        eave=0.45,
        verge=0.3,
    )


def _smokestack(p: Painter, f: Frame, u: float, v: float, foot: float, tall: float) -> None:
    """The boiler's stack at (u, v) up from `foot` to `tall`: riveted iron plates ringed at their
    joints, guyed with wire, and on top a wide funnel with a mesh over it that catches the sparks
    of the slabs and bark it burns, so they never reach the timber."""
    r = 0.46
    neck = tall - 2.6
    ridge = (MILL[2] + MILL[3]) / 2
    _rod3(p, f, (u, v, neck - 0.6), (u + 6.4, ridge, EAVE + RISE), 0.05, (112, 110, 108))
    _cylinder(p, f, (u, v, foot), (u, v, foot + 0.5), r + 0.22, shade(TIN, 0.8), r1=r, steps=14)
    _cylinder(p, f, (u, v, foot), (u, v, neck), r, STACK, r1=r * 0.92, steps=14, gloss=0.35)
    for z in np.arange(foot + 1.6, neck - 0.3, 1.8):
        _cylinder(p, f, (u, v, z), (u, v, z + 0.1), r + 0.03, shade(STACK, 1.3), steps=14)
    _cylinder(p, f, (u, v, neck), (u, v, neck + 1.5), r * 0.95, STACK, r1=1.3, steps=16, gloss=0.3)
    _cylinder(p, f, (u, v, neck + 1.5), (u, v, neck + 1.75), 1.34, shade(TIN, 0.75), steps=16)
    mesh = (110, 102, 98)
    _cylinder(
        p,
        f,
        (u, v, neck + 1.75),
        (u, v, neck + 2.5),
        1.3,
        mesh,
        r1=0.62,
        steps=16,
        cap=(40, 36, 36),
    )
    x, y = f.at(u, v, tall)
    for dx, dy, size, alpha in (
        (0.2, -0.9, 0.9, 0.62),
        (0.7, -2.3, 1.2, 0.5),
        (1.4, -4.0, 1.5, 0.38),
        (2.2, -6.0, 1.8, 0.24),
    ):
        puff = (x + (dx - size) * M, y + (dy - size) * M, x + (dx + size) * M, y + (dy + size) * M)
        p.soft([puff], (226, 224, 222), alpha, 0.4)


def _rollway(p: Painter, f: Frame, rng: random.Random) -> None:
    """The rollway before the mill's open end: three skids sloping up to its saw floor, felled
    logs rolled up on them in a pile, and two hands with cant hooks rolling the next one up to
    the carriage."""
    top, foot = MILL[2], -7.6

    def up(v: float) -> float:
        return 0.15 + (FLOOR - 0.15) * min(1.0, max(0.0, (v - foot) / (top - foot)))

    _cast(p, f, (-15.2, -5.4, -7.2, -3.2), 1.4, 0.4)
    for u in (-14.2, -10.5, -6.8):
        _rod3(p, f, (u, foot, up(foot)), (u, top, up(top)), 0.42, shade(BEAM, 0.9))
        _rod3(p, f, (u - 0.1, foot, up(foot) + 0.12), (u - 0.1, top, up(top) + 0.12), 0.1, POST)
    nearest = -0.3
    _camp_log(p, f, (-15.0, nearest), (-5.7, nearest), up(nearest) + 0.12, 0.5, rng, RED_BARK)
    for u, shirt, facing in ((-12.6, 1, 1), (-7.4, 0, -1)):
        spot = f.at(u, nearest - 1.3, up(nearest - 1.3) + 0.1)
        _camp_hand(p, *spot, CAMP_SHIRTS[shirt], "hook", facing)
    pile = (
        (0, -3.5, BROWN_BARK),
        (0, -4.6, GREY_BARK),
        (0, -5.7, DARK_BARK),
        (0, -6.8, GREY_BARK),
        (1, -5.15, DARK_BARK),
        (1, -6.25, RED_BARK),
    )
    for row, v, bark in pile:
        r = rng.uniform(0.5, 0.58)
        a, b = -15.1 + rng.uniform(-0.3, 0.6), -5.6 + rng.uniform(-0.7, 0.5)
        _camp_log(p, f, (a, v), (b, v), up(v) + 0.14 + row * 0.92, r, rng, bark)


def _crosscut(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """Two hands sawing a log on trestles into lengths at (u, v) with a long two-man crosscut
    saw, one to either side of it, the bolts they have cut lying by it."""
    _cast(p, f, (u - 3.0, u + 3.2, v - 0.5, v + 0.5), 1.0, 0.4)
    _camp_hand(p, *f.at(u + 0.1, v + 1.75), CAMP_SHIRTS[5], "saw", -1)
    for a in (-2.2, 1.6):
        for dv in (-0.6, 0.6):
            _rod3(p, f, (u + a, v - dv, 0.0), (u + a, v + dv, 1.6), 0.17, POST)
    _camp_log(p, f, (u - 3.0, v), (u + 3.0, v), 0.75, 0.42, rng, BROWN_BARK)
    blade = [(u, v - 1.25, 1.8), (u, v + 1.25, 1.8), (u, v + 1.2, 1.55), (u, v, 1.38)]
    _flat(p, f, [*blade, (u, v - 1.2, 1.55)], STEEL)
    for dv in (-1.3, 1.3):
        _rod3(p, f, (u, v + dv, 1.45), (u, v + dv, 2.0), 0.1, HONEY)
    _camp_hand(p, *f.at(u - 0.1, v - 1.75), CAMP_SHIRTS[2], "saw", 1)
    for a, dv in ((2.4, -1.5), (3.2, -1.2), (3.1, -2.1)):
        _camp_log(p, f, (u + a, v + dv), (u + a + 0.75, v + dv), 0.0, 0.38, rng, BROWN_BARK)


def _cut_ends(
    p: Painter, end: Face, wide: float, z0: float, z1: float, wood: RGB, rng: random.Random
) -> None:
    """The sawn ends of a layer of boards `wide` across in all from `z0` up to `z1` at the shaded
    end of a stack, paler than their faces, each its own shade."""
    boards = max(3, round(wide / 0.4))
    width = wide / boards
    for n in range(boards):
        cut = shade(wood, rng.uniform(0.92, 1.04))
        _pane(p, end, n * width, (n + 1) * width, z0, z1, cut, k=1.2)
        if n:
            _rod(p, end, (n * width, z0), (n * width, z1), 0.04, shade(wood, 0.96))


def _stack(
    p: Painter,
    f: Frame,
    ground: Ground,
    layers: int,
    wood: RGB,
    rng: random.Random,
    covered: bool = False,
) -> float:
    """Sawn boards stacked to dry on `ground`, lying along u: on bearers, each layer held off the
    next by sticks laid across it so the air goes through, their ends square and pale, under a
    sloping cover of old boards if `covered`. Returns how high its top lies."""
    u0, u1, v0, v1 = ground
    long, wide = u1 - u0, v1 - v0
    thick, gap, foot = 0.22, 0.12, 0.35
    _cast(p, f, ground, foot + layers * (thick + gap), 0.42)
    bearers = np.linspace(0.4, long - 0.4, 3 if long < 6 else 4)
    for a in bearers:
        _hall(p, f, (u0 + a - 0.16, u0 + a + 0.16, v0, v1), 0, foot, BEAM)
    z = foot
    boards = max(3, round(wide / 0.4))
    width = wide / boards
    for k in range(layers):
        tone = shade(wood, rng.uniform(0.93, 1.05))
        lit, end = _hall(p, f, (u0, u1, v0, v1), z, z + thick, tone)
        _pane(p, lit, 0, long, z, z + thick, tone)
        _cut_ends(p, end, wide, z, z + thick, tone, rng)
        z += thick
        if k < layers - 1:
            _pane(p, lit, 0, long, z, z + gap, GAP)
            _pane(p, end, 0, wide, z, z + gap, GAP)
            for a in bearers:
                _pane(p, lit, a - 0.1, a + 0.1, z, z + gap, shade(wood, 0.8))
            z += gap
    for n in range(boards):
        b = v0 + n * width
        quad = [(u0, b, z), (u1, b, z), (u1, b + width, z), (u0, b + width, z)]
        _flat(p, f, quad, shade(wood, rng.uniform(1.0, 1.1)))
        _rod3(p, f, (u0, b, z), (u1, b, z), 0.05, shade(wood, 0.82))
    if covered:
        for k, a in enumerate(np.arange(u0 - 0.3, u1 + 0.1, 0.62)):
            tone = shade(SILVERED, (0.96, 1.05, 0.9, 1.0)[k % 4])
            low, high = (a, v0 - 0.4, z + 0.12), (a, v1 + 0.2, z + 0.75)
            quad = [low, (a + 0.6, *low[1:]), (a + 0.6, *high[1:]), high]
            _face(p, f, quad, tone)
            _rod3(p, f, low, high, 0.05, shade(SILVERED, 0.7))
    return z


def _stackers(p: Painter, f: Frame, ground: Ground, rng: random.Random) -> None:
    """A stack of fresh boards on `ground` going up: a hand on top of it taking the next board
    from another who holds it up to him from the ground."""
    u0, _, v0, v1 = ground
    top = _stack(p, f, ground, 6, FRESH, rng)
    v = (v0 + v1) / 2
    _camp_hand(p, *f.at(u0 + 3.9, v, top), CAMP_SHIRTS[0], "saw", -1)
    _camp_hand(p, *f.at(u0 - 1.6, v), CAMP_SHIRTS[1], "saw", 1)
    low, high = (u0 - 1.5, v - 0.2, 1.2), (u0 + 3.6, v - 0.2, top + 1.1)
    _rod3(p, f, low, high, 0.3, shade(FRESH, 1.06))
    _rod3(p, f, *((a, b, z - 0.16) for a, b, z in (low, high)), 0.1, shade(FRESH, 0.66))


def _tramway(p: Painter, f: Frame, rng: random.Random) -> None:
    """The tramway out of the gable: two rails on sleepers, a lorry on them loaded with fresh
    boards chained between its stakes, and a hand with his shoulder to it."""
    u0, u1 = MILL[1], 18.6
    for u in np.arange(u0 + 0.5, u1, 0.9):
        _hall(p, f, (u - 0.17, u + 0.17, LINE - 1.1, LINE + 1.1), 0, 0.1, shade(BEAM, 0.9), BEAM)
    for v in (LINE - 0.62, LINE + 0.62):
        _rod3(p, f, (u0 + 0.1, v, 0.14), (u1, v, 0.14), 0.14, shade(STEEL, 0.5))
        _rod3(p, f, (u0 + 0.1, v, 0.2), (u1, v, 0.2), 0.07, shade(STEEL, 0.92))
    start, long = 12.4, 5.2
    _cast(p, f, (start, start + long, LINE - 0.9, LINE + 0.9), 2.2, 0.4)
    _camp_hand(p, *f.at(start - 1.1, LINE - 0.5), CAMP_SHIRTS[3], "saw", 1)
    at = _straight(start, LINE, 0.2)
    _block(p, f, at, (0, long), (-0.85, 0.85), (0.62, 0.86), GREEN, shade(GREEN, 1.2))
    for a in (1.0, long - 1.0):
        for r, colour in ((0.42, IRON), (0.28, shade(GREEN, 1.2)), (0.1, IRON)):
            _flat(p, f, _round(at(a, 0.88, 0.42), *UPRIGHT, r, 14), colour)
    z = 0.86
    end = Face(f, start + long + 0.2, LINE - 0.8, False)
    for _ in range(5):
        tone = shade(FRESH, rng.uniform(0.92, 1.04))
        load = (-0.2, long + 0.2), (-0.8, 0.8)
        _block(p, f, at, *load, (z, z + 0.24), tone, shade(FRESH, 1.08), 0.82)
        _cut_ends(p, end, 1.6, z + 0.2, z + 0.44, tone, rng)
        z += 0.25
    for s in (-0.4, 0.0, 0.4):
        _rod3(p, f, at(-0.2, s, z), at(long + 0.2, s, z), 0.05, shade(FRESH, 0.9))
    for a in (1.0, long - 1.0):
        _rod3(p, f, at(a, 0.86, 0.7), at(a, 0.86, z + 0.15), 0.14, IRON)
        _rod3(p, f, at(a, 0.86, z + 0.05), at(a, -0.86, z + 0.05), 0.08, IRON)


def _heap(
    p: Painter, f: Frame, u: float, v: float, r: float, tall: float, rng: random.Random
) -> None:
    """A cone of sawdust `r` metres round its foot and `tall` high at (u, v), lit by the way each
    side of it faces, its fresh top paler than its old foot, streaked where the dust has slid."""
    x, y = f.at(u, v)
    w = r * M * 1.42
    _oval_glaze(p, x - w, y - w * 0.4, x + w * 1.35, y + w * 0.55, (34, 30, 22), 0.28)
    rings = ((0.0, 1.0), (0.12, 0.86), (0.32, 0.62), (0.6, 0.34), (0.86, 0.12), (1.0, 0.0))
    count = 22
    towards = _towards()
    for (h0, g0), (h1, g1) in pairwise(rings):
        for k in range(count):
            t0, t1 = 2 * math.pi * k / count, 2 * math.pi * (k + 1) / count
            mid = (t0 + t1) / 2
            n = (math.cos(mid), math.sin(mid), r / tall)
            if _dot(n, towards) < 0:
                continue
            tone = _tone(n) * (0.9 + 0.16 * h1) * rng.uniform(0.97, 1.03)
            spots = ((h0, g0, t0), (h0, g0, t1), (h1, g1, t1), (h1, g1, t0))
            quad = [
                (u + r * g * math.cos(a), v + r * g * math.sin(a), tall * h) for h, g, a in spots
            ]
            p.polygon([f.at(*q) for q in quad], shade(SAWDUST, tone))


def _dust_trough(p: Painter, f: Frame, rng: random.Random) -> None:
    """The trough on its trestle that carries the sawdust out of the mill's back corner and lets
    it fall on a tall cone in the yard."""
    u, v, tall = 13.9, 8.2, 2.6
    start, stop = (MILL[1], v, 3.9), (u + 0.1, v, 4.9)
    mu, mz = start[0] + 1.9, start[2] + 0.42
    for dv in (-1, 1):
        _rod3(p, f, (mu, v + dv * 0.95, 0.0), (mu, v + dv * 0.4, mz), 0.18, POST)
    _rod3(p, f, (mu, v - 0.7, 1.7), (mu, v + 0.7, 1.7), 0.14, POST)
    _rod3(p, f, (mu, v - 0.4, mz - 1.1), (u - 0.7, v - 0.4, stop[2] - 0.2), 0.14, POST)
    _heap(p, f, u, v, 2.3, tall, rng)
    for dv, up, wide, colour in (
        (0.42, 0.2, 0.32, shade(POST, 0.8)),
        (0.0, 0.12, 0.6, SAWDUST),
        (-0.42, 0.06, 0.38, shade(POST, 1.14)),
    ):
        a, b = (start[0], v + dv, start[2] + up), (stop[0], v + dv, stop[2] + up)
        _rod3(p, f, a, b, wide, colour)
    x, y = f.at(*stop)
    p.soft([(x - 0.3 * M, y, x + 0.3 * M, y + 2.4 * M)], SAWDUST, 0.85, 0.12)


def _barrow(p: Painter, f: Frame, u: float, v: float) -> None:
    """A wooden wheelbarrow heaped with sawdust standing on its legs at (u, v), its wheel on and
    its handles back along u."""
    wood = shade(BOARD, 1.12)
    at = _straight(u, v)
    for s in (-0.3, 0.3):
        _rod3(p, f, at(-0.9, s, 0.62), at(0.9, s * 0.4, 0.3), 0.1, shade(wood, 0.8))
        _rod3(p, f, at(-0.25, s, 0.5), at(-0.3, s, 0.0), 0.1, shade(wood, 0.7))
    for r, colour in ((0.27, IRON), (0.14, wood)):
        _flat(p, f, _round(at(1.0, 0.05, 0.28), *UPRIGHT, r, 12), colour)
    _block(p, f, at, (-0.4, 0.75), (-0.38, 0.38), (0.42, 0.78), wood, shade(SAWDUST, 0.9), 0.8)
    peak = at(0.15, 0.0, 1.12)
    rim = [at(a, s, 0.78) for a, s in ((-0.36, 0.34), (0.7, 0.34), (0.7, -0.34), (-0.36, -0.34))]
    for a, b in ((2, 3), (3, 0), (1, 2), (0, 1)):
        _face(p, f, [rim[a], rim[b], peak], SAWDUST)


def _spill(p: Painter, f: Frame, rng: random.Random) -> None:
    """The dust that drops through the floor under the saw, spilling out before the mill in a
    heap, and a hand shovelling it into his barrow."""
    u, v = 1.6, 0.0
    _heap(p, f, u, v, 1.55, 1.2, rng)
    _camp_hand(p, *f.at(u + 2.1, v - 0.5), CAMP_SHIRTS[2], "hook", -1)
    _barrow(p, f, u + 3.7, v - 0.7)


def sawmill() -> Sprite:
    """A steam sawmill of about 1850, about 37 m from its boiler house to its sawdust: a long mill
    of weathered upright boards under a roof of shakes, water barrels and a louvred lantern along
    its ridge, its front open on a log riding its green carriage into a circular saw 3 m across and
    on the boards running out behind it, an old blade hung in its gable; at one end a boiler
    house of fieldstone under red tin, its fire glowing and its iron stack wearing a wide spark
    catcher; before it logs on a rollway, two hands rolling the next one up, two more at a long
    crosscut saw, dust shovelled into a barrow from under the saw, boards being stacked to dry and
    a stack under its cover; and at the other end a lorry of fresh boards on a tramway and a trough
    pouring sawdust on a tall cone."""
    p, f = site(46, 14, 70)
    yard = [
        (-17.5, 4.0),
        (-19.0, 0.0),
        (-16.8, -8.8),
        (16.4, -8.8),
        (21.0, 1.0),
        (18.0, 9.0),
        (9.0, 10.5),
    ]
    lay_yard(p, f, yard, "earth", 7, fray=0.4)
    for u, v, wide, deep in ((1.8, -0.4, 4.6, 2.6), (-1.9, -4.5, 2.6, 2.0), (11.6, 6.6, 3.4, 3.0)):
        x, y = f.at(u, v)
        dust = (x - wide * M, y - deep * M / 2, x + wide * M, y + deep * M / 2)
        p.soft([dust], SAWDUST, 0.42, 0.7)
    drying = (11.6, 17.2, -7.2, -5.1)
    in_depth(
        [
            (-17.0, 9.4, lambda: _boiler_house(p, f, random.Random(1))),
            (-17.0, 9.3, lambda: _smokestack(p, f, -14.6, 7.6, 5.0, 14.5)),
            (-11.5, 10.0, lambda: _mill(p, f, random.Random(2))),
            (-15.6, 2.6, lambda: _slabs(p, f, -17.2, 2.2, random.Random(4))),
            (-10.0, -1.0, lambda: _rollway(p, f, random.Random(5))),
            (13.9, 8.6, lambda: _dust_trough(p, f, random.Random(6))),
            (14.5, 3.5, lambda: _tramway(p, f, random.Random(7))),
            (1.5, 0.1, lambda: _spill(p, f, random.Random(8))),
            (-1.9, -4.4, lambda: _crosscut(p, f, -1.9, -4.4, random.Random(9))),
            (5.0, -6.7, lambda: _stackers(p, f, (4.6, 10.2, -7.5, -5.3), random.Random(10))),
            (14.0, -6.5, lambda: _stack(p, f, drying, 5, HONEY, random.Random(11), True)),
        ]
    )
    return p.sprite()
