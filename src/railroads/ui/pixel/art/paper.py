"""Paper mills, small, big and mega, modelled in metres like the homes (parts.METRE).

The country paper mill is a mill of pale stone by its race: a timber water wheel turning in a
stone-lined race at its foot, a drying loft of white louvres over its two stone storeys with paper
hanging to dry behind them, a low pulp house with its vat fire smoking, a hoist over the loading
door in its gable, a heap of pale wood chips, and reels and reams of white paper going out on a
dray. The big mill adds a long machine hall for a Fourdrinier paper machine, venting steam from
its ridge, two riveted pulp digesters on their walkway and a great chip heap. The mega mill is a
great paper works filling its whole cell: a chip conveyor climbing to the feed loft over four
digesters, the old mill grown two tiers of drying louvres and fed from its mill pond, two long
machine halls, a stack of its own and a yard of reels with its drive down to the gate."""

import math
import random
from collections.abc import Callable
from itertools import pairwise

import numpy as np

from railroads.ui.pixel.art import grounds
from railroads.ui.pixel.art.arms_and_rails import (
    _block,
    _cylinder,
    _dot,
    _face,
    _normal,
    _rod3,
    _seen_through,
    _straight,
    _tone,
    _towards,
)
from railroads.ui.pixel.art.homes import (
    Face,
    Frame,
    Slope,
    _caps,
    _hall,
    _ledge,
    _pane,
    _rod,
    _roof_plane,
    _strip,
)
from railroads.ui.pixel.art.luxury_houses import _lux_horse, _lux_wheel
from railroads.ui.pixel.art.painter import RGB, Painter, Point, Sprite, along_hex, shade
from railroads.ui.pixel.art.parts import METRE, _bar

M = METRE

type Vec = tuple[float, float, float]

PAPER_STONE: RGB = (196, 188, 168)
PAPER_DRESSING: RGB = (226, 220, 202)
PAPER_SLATE: RGB = (94, 104, 120)
PAPER_TAR: RGB = (58, 52, 50)
PAPER_LOUVRE: RGB = (232, 228, 216)
PAPER_LOFT_DARK: RGB = (40, 36, 38)
PAPER_SHEET: RGB = (244, 242, 232)
PAPER_WHITE: RGB = (246, 244, 236)
PAPER_CORE: RGB = (120, 96, 70)
PAPER_WRAP: RGB = (196, 166, 120)
PAPER_STRING: RGB = (120, 92, 64)
PAPER_CHIPS: RGB = (222, 196, 142)
PAPER_BARK: RGB = (112, 84, 60)
PAPER_TIMBER: RGB = (108, 80, 58)
PAPER_IRON: RGB = (54, 56, 62)
PAPER_DOOR: RGB = (66, 88, 74)
PAPER_FRAME: RGB = (236, 234, 226)
PAPER_GLASS: RGB = (52, 62, 78)
PAPER_DEEP: RGB = (46, 70, 78)
PAPER_WATER: RGB = (74, 106, 114)
PAPER_SKY: RGB = (170, 198, 212)
PAPER_FOAM: RGB = (240, 246, 248)
PAPER_WEED: RGB = (66, 84, 52)
PAPER_SMOKE: RGB = (226, 224, 224)
PAPER_STEAM: RGB = (244, 244, 246)
PAPER_SKIN: RGB = (230, 188, 156)


def _paper_canvas(
    width: float, height: float, anchor: tuple[float, float], centre: tuple[float, float]
) -> tuple[Painter, Frame]:
    """A painter `width` by `height` units with the ground point `centre` (u, v) on its anchor."""
    p = Painter(width, height, anchor)
    u, v = centre
    return p, Frame(-(u + v) * M, -(u - v) * M / 2)


def _paper_clip(points: list[Vec], floor: float) -> list[Vec]:
    """The part of a polygon in metres standing at or above `floor`."""
    out: list[Vec] = []
    for a, b in zip(points, points[1:] + points[:1], strict=True):
        above_a, above_b = a[2] >= floor, b[2] >= floor
        if above_a:
            out.append(a)
        if above_a != above_b:
            t = (floor - a[2]) / (b[2] - a[2])
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, floor))
    return out


def _paper_poly(p: Painter, f: Frame, points: list[Vec], colour: RGB, floor: float) -> None:
    shown = _paper_clip(points, floor)
    if len(shown) >= 3:
        p.polygon([f.at(*q) for q in shown], colour)


def _paper_rod(
    p: Painter, f: Frame, a: Vec, b: Vec, wide: float, colour: RGB, floor: float
) -> None:
    """A bar `wide` metres thick from `a` to `b`, cut where it dips under `floor`."""
    if a[2] < floor and b[2] < floor:
        return
    if a[2] < floor or b[2] < floor:
        low, high = (a, b) if a[2] < floor else (b, a)
        t = (floor - low[2]) / (high[2] - low[2])
        low = (low[0] + (high[0] - low[0]) * t, low[1] + (high[1] - low[1]) * t, floor)
        a, b = low, high
    _rod3(p, f, a, b, wide, colour)


# Walls.


def _paper_stonework(
    p: Painter,
    face: Face,
    s0: float,
    s1: float,
    z0: float,
    z1: float,
    stone: RGB,
    rng: random.Random,
    top: Callable[[float], float] | None = None,
) -> None:
    """Coursed squared stone over a wall from `s0` to `s1` along it and `z0` up to `z1` (or up to
    `top(s)` under a gable): courses of blocks each its own shade, the mortar lines between them,
    and the wall darkened by the damp along its foot."""
    _pane(p, face, s0, s1, z0, z1 if top is None else z0, stone)
    z = z0
    row = 0
    while z < z1 - 0.12:
        high = 0.34 if row % 3 else 0.42
        z_top = min(z + high, z1)
        s = s0 - rng.uniform(0, 0.5)
        while s < s1:
            long = rng.uniform(0.55, 1.05)
            a, b = max(s, s0), min(s + long, s1)
            if top is not None and (top(a) < z_top or top(b) < z_top):
                s += long
                continue
            if b - a > 0.1:
                tint = shade(stone, rng.uniform(0.88, 1.09))
                _pane(p, face, a + 0.03, b - 0.03, z + 0.035, z_top - 0.03, tint)
                if rng.random() < 0.25:
                    _pane(p, face, a + 0.05, b - 0.05, z_top - 0.1, z_top - 0.04, tint, k=1.08)
            s += long
        z, row = z_top, row + 1
    if top is None:
        _paper_damp(p, face, s0, s1, z0, min(z0 + 0.9, z1))


def _paper_damp(p: Painter, face: Face, s0: float, s1: float, z0: float, z1: float) -> None:
    """The damp and grime of the years darkening a wall's foot, fading upwards."""
    steps = 4
    for k in range(steps):
        a = z0 + (z1 - z0) * k / steps
        b = z0 + (z1 - z0) * (k + 1) / steps
        p.glaze(
            [face.at(s0, a), face.at(s1, a), face.at(s1, b), face.at(s0, b)],
            (52, 48, 36),
            0.16 * (1 - k / steps),
        )


def _paper_quoins(p: Painter, face: Face, s: float, z0: float, z1: float, left: bool) -> None:
    """Dressed stones up a corner of a wall at `s` along it, long and short in turn."""
    z, k = z0, 0
    while z + 0.38 <= z1:
        wide = 0.62 if k % 2 == 0 else 0.36
        a, b = (s, s + wide) if left else (s - wide, s)
        _pane(p, face, a, b, z + 0.03, z + 0.37, PAPER_DRESSING)
        z, k = z + 0.4, k + 1


def _paper_window(
    p: Painter, face: Face, s: float, z0: float, z1: float, wide: float, wall: RGB, lit: int = 0
) -> None:
    """A small-paned mill window `wide` across about `s`, from its sill `z0` to its head `z1`, in
    a dressed stone surround: a lintel with a keystone over it, a sill under it, the reveal on one
    side, a white frame and its glazing bars, the sky catching its top panes and, if `lit`, a
    lamp's glow in its lower ones."""
    s0, s1 = s - wide / 2, s + wide / 2
    _pane(p, face, s0 - 0.14, s1 + 0.14, z1, z1 + 0.32, PAPER_DRESSING)
    _pane(p, face, s - 0.12, s + 0.12, z1 - 0.04, z1 + 0.4, PAPER_DRESSING, k=1.05)
    _pane(p, face, s0, s1, z0, z1, shade(wall, 0.5))
    f0, f1 = (s0 + 0.1, s1) if face.lit else (s0, s1 - 0.1)
    _pane(p, face, f0, f1, z0, z1 - 0.02, PAPER_FRAME)
    g0, g1, h0, h1 = f0 + 0.07, f1 - 0.07, z0 + 0.07, z1 - 0.08
    _pane(p, face, g0, g1, h0, h1, PAPER_GLASS)
    if lit:
        _pane(p, face, g0, g1, h0, h0 + (h1 - h0) * 0.45, (150, 120, 78))
    p.polygon(
        [face.at(g0, h1), face.at(g0 + (g1 - g0) * 0.7, h1), face.at(g0, h1 - (h1 - h0) * 0.6)],
        face.tone(shade(PAPER_GLASS, 1.7)),
    )
    for k in (1, 2):
        sx = g0 + (g1 - g0) * k / 3
        _rod(p, face, (sx, h0), (sx, h1), 0.05, PAPER_FRAME)
    for k in (1, 2, 3):
        zz = h0 + (h1 - h0) * k / 4
        _rod(p, face, (g0, zz), (g1, zz), 0.05, PAPER_FRAME)
    _ledge(p, face, s0 - 0.12, s1 + 0.12, z0, 0.14, 0.14, PAPER_DRESSING)
    p.glaze(
        [face.at(s0 + 0.1, z0 - 0.14), face.at(s1 - 0.1, z0 - 0.14), face.at(s, z0 - 1.0)],
        (60, 56, 44),
        0.12,
    )


def _paper_door(
    p: Painter,
    face: Face,
    s: float,
    wide: float,
    z0: float,
    tall: float,
    wall: RGB,
    leaves: int = 2,
    ajar: bool = False,
) -> None:
    """A planked door `wide` across about `s` from `z0` up `tall`, its leaves `leaves`, in a
    dressed stone surround with a lintel, iron strap hinges across its planks; one leaf standing
    open on the dark inside if `ajar`."""
    s0, s1 = s - wide / 2, s + wide / 2
    top = z0 + tall
    _pane(p, face, s0 - 0.18, s1 + 0.18, z0, top + 0.36, PAPER_DRESSING)
    _pane(p, face, s0, s1, z0, top, shade(wall, 0.4))
    l0, l1 = (s0 + 0.1, s1) if face.lit else (s0, s1 - 0.1)
    leaf = (l1 - l0) / leaves
    for k in range(leaves):
        a, b = l0 + leaf * k, l0 + leaf * (k + 1)
        if ajar and k == leaves - 1:
            _pane(p, face, a, b, z0, top - 0.02, (34, 30, 30))
            continue
        _pane(p, face, a + 0.02, b - 0.02, z0, top - 0.02, PAPER_DOOR)
        planks = max(2, round((b - a) / 0.2))
        for n in range(1, planks):
            sx = a + (b - a) * n / planks
            _rod(p, face, (sx, z0 + 0.04), (sx, top - 0.06), 0.025, shade(PAPER_DOOR, 0.72))
        for zz in (z0 + tall * 0.2, z0 + tall * 0.78):
            hinge = (a + 0.05, b - 0.3) if k == 0 else (a + 0.3, b - 0.05)
            _rod(p, face, (hinge[0], zz), (hinge[1], zz), 0.07, PAPER_IRON)
    p.glaze(
        [face.at(s0, top), face.at(s1, top), face.at(s1, top - 0.25), face.at(s0, top - 0.25)],
        (10, 10, 20),
        0.3,
    )


def _paper_louvres(
    p: Painter,
    face: Face,
    s0: float,
    s1: float,
    z0: float,
    z1: float,
    bays: int,
    sheets: tuple[int, ...] = (),
    top: Callable[[float], float] | None = None,
) -> None:
    """The louvred side of a drying loft from `s0` to `s1` along a wall and `z0` up to `z1` (or to
    `top(s)` under a gable): tarred posts and rails framing `bays` bays of white louvre boards,
    each board lit along its upper edge over the dark slot under it, and in the bays of `sheets`
    the louvres opened wide on paper hanging white to dry inside."""
    ceiling = top or (lambda s: z1)
    _pane(p, face, s0, s1, z0, z0 + 0.3, PAPER_TAR)
    width = (s1 - s0) / bays
    post = 0.24
    for b in range(bays):
        a0, a1 = s0 + b * width + post / 2, s0 + (b + 1) * width - post / 2
        if a1 - a0 < 0.2:
            continue
        open_bay = b in sheets
        hi0, hi1 = ceiling(a0) - 0.18, ceiling(a1) - 0.18
        inside = PAPER_SHEET if open_bay else PAPER_LOFT_DARK
        p.polygon(
            [face.at(a0, z0 + 0.3), face.at(a1, z0 + 0.3), face.at(a1, hi1), face.at(a0, hi0)],
            face.tone(inside),
        )
        if open_bay:
            for k in range(4):
                sx = a0 + (a1 - a0) * (k + 0.5) / 4
                _rod(
                    p,
                    face,
                    (sx, z0 + 0.4),
                    (sx, min(hi0, hi1) - 0.1),
                    0.06,
                    shade(PAPER_SHEET, 0.62),
                )
        pitch = 0.32
        board = pitch * (0.34 if open_bay else 0.58)

        def ceiling_at(
            s: float, a0: float = a0, a1: float = a1, h0: float = hi0, h1: float = hi1
        ) -> float:
            return h0 + (h1 - h0) * (s - a0) / (a1 - a0)

        z = z0 + 0.42
        while z + 0.06 < max(hi0, hi1):
            outline = _paper_under([(a0, z), (a1, z), (a1, z + board), (a0, z + board)], ceiling_at)
            if len(outline) >= 3:
                p.polygon([face.at(s, h, 0.05) for s, h in outline], face.tone(PAPER_LOUVRE))
                lo, hi = min(s for s, _ in outline), max(s for s, _ in outline)
                lip = z + board
                if ceiling_at(lo) > lip and ceiling_at(hi) > lip:
                    _bar(
                        p,
                        face.at(lo, lip, 0.05),
                        face.at(hi, lip, 0.05),
                        0.04 * M,
                        face.tone(shade(PAPER_LOUVRE, 1.1)),
                    )
                _bar(
                    p,
                    face.at(lo, z, 0.05),
                    face.at(hi, z, 0.05),
                    0.03 * M,
                    face.tone(shade(PAPER_LOUVRE, 0.7)),
                )
            z += pitch
    for b in range(bays + 1):
        sx = s0 + b * width
        sx = min(max(sx, s0 + post / 2), s1 - post / 2)
        hi = ceiling(sx)
        _pane(p, face, sx - post / 2, sx + post / 2, z0, hi, PAPER_TAR, o=0.08)
        edge = sx + post / 2 if face.lit else sx - post / 2
        p.polygon(
            [
                face.at(edge, z0),
                face.at(edge, z0, 0.08),
                face.at(edge, hi, 0.08),
                face.at(edge, hi),
            ],
            shade(PAPER_TAR, 0.7 if face.lit else 0.9),
        )
    _ledge(p, face, s0, s1, z0 + 0.3, 0.12, 0.12, shade(PAPER_TAR, 1.2))
    if top is None:
        _pane(p, face, s0, s1, z1 - 0.22, z1, PAPER_TAR, o=0.04)


def _paper_under(
    outline: list[tuple[float, float]], ceiling: Callable[[float], float]
) -> list[tuple[float, float]]:
    """The part of an outline (s, z) on a wall lying under the straight line `ceiling`."""
    out: list[tuple[float, float]] = []
    for a, b in zip(outline, outline[1:] + outline[:1], strict=True):
        da, db = ceiling(a[0]) - a[1], ceiling(b[0]) - b[1]
        if da >= 0:
            out.append(a)
        if (da >= 0) != (db >= 0):
            t = da / (da - db)
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out


# Roofs.


def _paper_roof(
    p: Painter,
    f: Frame,
    block: tuple[float, float, float, float],
    eave: float,
    rise: float,
    colour: RGB,
    rng: random.Random,
    part: str = "both",
    verge: float = 0.35,
    end_verge: float | None = None,
) -> tuple[Slope, Slope]:
    """A slate roof with its ridge along `block` (u0, u1, v0, v1), its eaves `eave` up and its
    ridge `rise` over them, overhanging its gables by `verge` (at its shaded end by `end_verge`
    if given, none where it ends against a taller wall); its back slope or its front slope with
    the capping on its ridge, or both. Returns the front and back slopes."""
    u0, u1, v0, v1 = block
    deep = v1 - v0
    e = 0.4
    k = rise / (deep / 2)
    ze = eave - e * k
    end = verge if end_verge is None else end_verge
    long = u1 - u0 + verge + end
    top = ((0.0, deep / 2 + e), (long, deep / 2 + e))
    back = Slope((u1 + end, v1 + e, ze), (-1, 0), (0, -1), k, long, top)
    front = Slope((u0 - verge, v0 - e, ze), (1, 0), (0, 1), k, long, top)
    if part in ("back", "both"):
        _roof_plane(p, f, back, shade(colour, 0.66), "slate", rng)
    if part in ("front", "both"):
        _roof_plane(p, f, front, colour, "slate", rng)
        _caps(p, f, front, shade(colour, 0.9))
    return front, back


def _paper_verge(p: Painter, f: Frame, front: Slope, back: Slope, colour: RGB, board: RGB) -> None:
    """The overhang of a roof's two slopes over the gable at its shaded end, a white bargeboard
    under it."""
    _strip(p, f, back, 0, 0.36, shade(colour, 0.62))
    a = front.length
    _strip(p, f, front, a - 0.36, a, shade(colour, 0.85))
    ridge_f = front.spot(a, front.reach(a))
    for slope, at in ((front, a), (back, 0.0)):
        foot = slope.spot(at, 0)
        _bar(p, f.at(*foot), f.at(*ridge_f), 0.2 * M, board)
        _bar(
            p,
            f.at(foot[0], foot[1], foot[2] - 0.2),
            f.at(ridge_f[0], ridge_f[1], ridge_f[2] - 0.2),
            0.08 * M,
            shade(board, 0.6),
        )


def _paper_gutter(p: Painter, f: Frame, front: Slope) -> None:
    a, b = front.spot(0, 0), front.spot(front.length, 0)
    lo = (a[0], a[1] - 0.08, a[2] - 0.12), (b[0], b[1] - 0.08, b[2] - 0.12)
    _rod3(p, f, *lo, 0.16, (70, 72, 78))
    _rod3(
        p,
        f,
        (lo[0][0], lo[0][1], lo[0][2] + 0.06),
        (lo[1][0], lo[1][1], lo[1][2] + 0.06),
        0.05,
        (118, 120, 128),
    )


# Water.


def _paper_water(
    p: Painter,
    f: Frame,
    u: tuple[float, float],
    v: tuple[float, float],
    z: float,
    rng: random.Random,
    churn: tuple[float, ...] = (),
    flow: int = 1,
) -> None:
    """The surface of the race from `u` to `v` `z` up: deep and dark where the far wall's shadow
    falls on it, catching the sky nearer the eye, long glints running with the current, and white
    water churned up below each of `churn` along it, spreading downstream (`flow`)."""
    (u0, u1), (v0, v1) = u, v
    bands = 10
    for k in range(bands):
        t0, t1 = k / bands, (k + 1) / bands
        mix = (t0 + t1) / 2
        deep, mid, sky = np.array(PAPER_DEEP), np.array(PAPER_WATER), np.array(PAPER_SKY)
        colour = mid + (deep - mid) * min(1.0, mix * 1.6) if mix < 0.6 else deep
        colour = colour + (sky - colour) * max(0.0, 0.45 - mix) * 0.9
        a, b = v0 + (v1 - v0) * t0, v0 + (v1 - v0) * t1
        p.polygon(
            [f.at(u0, a, z), f.at(u1, a, z), f.at(u1, b, z), f.at(u0, b, z)],
            tuple(int(c) for c in colour),
        )
    for _ in range(int((u1 - u0) * 1.6)):
        uu = rng.uniform(u0, u1)
        vv = rng.uniform(v0, v0 + (v1 - v0) * 0.85)
        long = rng.uniform(0.6, 2.2)
        wobble = rng.uniform(-0.08, 0.08)
        p.glaze(
            [
                f.at(uu, vv, z),
                f.at(uu + long, vv + wobble, z),
                f.at(uu + long, vv + wobble + 0.07, z),
                f.at(uu, vv + 0.09, z),
            ],
            PAPER_SKY,
            rng.uniform(0.35, 0.7),
        )
    for c in churn:
        for _ in range(26):
            reach = abs(rng.gauss(0, 1.6))
            uu = c + flow * reach
            vv = rng.uniform(v0 + 0.2, v1 - 0.25)
            r = max(0.06, 0.22 - reach * 0.04) * rng.uniform(0.7, 1.3)
            if not u0 < uu < u1:
                continue
            x, y = f.at(uu, vv, z)
            p.blob(x - r * M * 1.6, y - r * M * 0.6, x + r * M * 1.6, y + r * M * 0.6, PAPER_FOAM)
        for _ in range(6):
            uu = c + flow * rng.uniform(0.4, 3.5)
            vv = rng.uniform(v0 + 0.3, v1 - 0.3)
            if u0 < uu < u1 and u0 < uu + flow * 1.2 < u1:
                p.glaze(
                    [
                        f.at(uu, vv, z),
                        f.at(uu + flow * 1.2, vv + 0.05, z),
                        f.at(uu + flow * 1.2, vv + 0.12, z),
                        f.at(uu, vv + 0.1, z),
                    ],
                    PAPER_FOAM,
                    0.6,
                )


def _paper_race_walls(
    p: Painter,
    f: Frame,
    u: tuple[float, float],
    v: tuple[float, float],
    z: float,
    rng: random.Random,
    head: bool = True,
) -> None:
    """The stone sides of the race seen down into it: its far wall, lit, and its upstream end with
    the dark mouth of the culvert the water comes out of, a band of weed and wet stone along the
    waterline."""
    (u0, u1), (v0, v1) = u, v
    far = Face(f, u0, v1, True)
    stone = shade(PAPER_STONE, 0.78)
    _paper_stonework(p, far, 0, u1 - u0, z - 0.3, 0, stone, rng)
    _pane(p, far, 0, u1 - u0, z - 0.3, z + 0.28, shade(PAPER_WEED, 0.9))
    for s in np.arange(0.2, u1 - u0, 0.35):
        _rod(p, far, (s, z + 0.24), (s + 0.05, z + rng.uniform(0.32, 0.5)), 0.08, PAPER_WEED)
    end = Face(f, u0, v0, False)
    _paper_stonework(p, end, 0, v1 - v0, z - 0.3, 0, shade(PAPER_STONE, 0.84), rng)
    if head:
        mid = (v1 - v0) / 2
        arch = [
            end.at(mid + 0.95 * math.cos(t), z + 0.2 + 0.7 * math.sin(t))
            for t in np.linspace(0, math.pi, 12)
        ]
        p.polygon(arch, (24, 26, 30))
        for t in np.linspace(0.1, math.pi - 0.1, 9):
            a = end.at(mid + 1.05 * math.cos(t), z + 0.2 + 0.8 * math.sin(t))
            b = end.at(mid + 1.3 * math.cos(t), z + 0.2 + 1.05 * math.sin(t))
            _bar(p, a, b, 0.16 * M, end.tone(PAPER_DRESSING, 0.9))
        _pane(p, end, mid - 0.95, mid + 0.95, z, z + 0.22, PAPER_FOAM, o=0.05)


def _paper_coping(
    p: Painter, f: Frame, u: tuple[float, float], v: tuple[float, float], rng: random.Random
) -> None:
    """A row of coping stones along the race's edge from `u[0]` to `u[1]` over the ground from
    `v[0]` to `v[1]`, lit on top, their faces showing a little over the ground."""
    u0, u1 = u
    v0, v1 = v
    s = u0
    while s < u1 - 0.05:
        long = min(rng.uniform(0.8, 1.2), u1 - s)
        tint = shade(PAPER_DRESSING, rng.uniform(0.86, 1.0))
        _block(
            p,
            f,
            _straight(0, 0),
            (s + 0.02, s + long - 0.02),
            (-v1, -v0),
            (0, 0.14),
            tint,
            tint,
            0.8,
        )
        s += long


def _paper_sluice(
    p: Painter, f: Frame, u: float, v: tuple[float, float], z: float, below: bool
) -> None:
    """The sluice gate at the head of the race at `u` across `v`: its board in the water `z` up,
    drawn `below` the ground seen into the race, or else its oak frame over the copings, the rack
    that lifts it and the iron hand wheel that turns it."""
    v0, v1 = v
    oak = shade(PAPER_TIMBER, 0.9)
    if below:
        board = [(u, v0, z - 0.1), (u, v1, z - 0.1), (u, v1, 0.5), (u, v0, 0.5)]
        _face(p, f, board, oak, 0.7)
        for vv in np.linspace(v0 + 0.3, v1 - 0.3, 5):
            _rod3(p, f, (u + 0.02, vv, z), (u + 0.02, vv, 0.5), 0.03, shade(oak, 0.7))
        return
    for vv in (v0 - 0.15, v1 + 0.15):
        _block(
            p,
            f,
            _straight(0, 0),
            (u - 0.15, u + 0.15),
            (-vv - 0.15, -vv + 0.15),
            (0, 1.9),
            oak,
            oak,
            0.7,
        )
    _block(
        p,
        f,
        _straight(0, 0),
        (u - 0.17, u + 0.17),
        (-v1 - 0.3, -v0 + 0.3),
        (1.9, 2.15),
        oak,
        oak,
        0.7,
    )
    board = [(u + 0.16, v0, 0.0), (u + 0.16, v1, 0.0), (u + 0.16, v1, 0.5), (u + 0.16, v0, 0.5)]
    _face(p, f, board, oak, 0.7)
    mid = (v0 + v1) / 2
    _rod3(p, f, (u + 0.1, mid, 0.5), (u + 0.1, mid, 2.7), 0.1, PAPER_IRON)
    x, y = f.at(u + 0.3, mid - 0.4, 2.4)
    q = 0.42 * M
    p.ellipse(x - q * 0.5, y - q, x + q * 0.5, y + q, shade(PAPER_IRON, 1.3))
    _bar(p, (x, y - q), (x, y + q), 0.05 * M, PAPER_IRON)
    _bar(p, (x - q * 0.5, y), (x + q * 0.5, y), 0.05 * M, PAPER_IRON)


# Things in the yard.


def _paper_heap(
    p: Painter,
    f: Frame,
    centre: tuple[float, float],
    radius: tuple[float, float],
    high: float,
    colour: RGB,
    rng: random.Random,
    specks: int = 160,
) -> None:
    """A heap of loose wood chips at `centre`, `radius` metres round along u and v and `high`
    tall, tipped in lobes: lumpy facets toned by the light, chips of every shade from fresh to
    weathered flecked all over it, bits of bark among them, and chips spilt round its foot."""
    cu, cv = centre
    ru, rv = radius
    rings, turns = 9, 36
    phase = rng.uniform(0, 2 * math.pi)
    lumps = {(i, j): rng.uniform(-0.1, 0.1) for i in range(rings + 1) for j in range(turns)}

    def height(t: float, a: float, j: int, i: int) -> float:
        lobes = 1 + 0.16 * math.sin(3 * a + phase) * t
        return (
            high
            * max(0.0, 1 - t**1.4) ** 0.8
            * lobes
            * (1 + lumps[(i, j % turns)] * t * (1 - t) * 2)
        )

    def at(i: int, j: int) -> Vec:
        t = i / rings
        a = 2 * math.pi * j / turns
        wobble = 1 + 0.07 * math.sin(2 * a + phase * 1.7)
        return (
            cu + ru * t * wobble * math.cos(a),
            cv + rv * t * wobble * math.sin(a),
            height(t, a, j, i),
        )

    for _ in range(specks // 3):
        a = rng.uniform(0, 2 * math.pi)
        t = rng.uniform(1.0, 1.25)
        x, y = f.at(cu + ru * t * math.cos(a), cv + rv * t * math.sin(a))
        r = rng.uniform(0.05, 0.09) * M
        p.blob(x - r * 1.5, y - r, x + r * 1.5, y + r, shade(colour, rng.uniform(0.72, 1.08)))
    facets = []
    for i in range(rings):
        for j in range(turns):
            quad = [at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)]
            if i == 0:
                quad = [at(0, 0), at(1, j), at(1, j + 1)]
            n = _normal(quad)
            if n[2] < 0:
                n = (-n[0], -n[1], -n[2])
            if _dot(n, _towards()) <= 0:
                continue
            depth = sum(_dot(q, _towards()) for q in quad) / len(quad)
            facets.append((depth, quad, n))
    tones = []
    for _, quad, n in sorted(facets, key=lambda item: item[0]):
        tone = _tone(n) * 1.04
        p.polygon([f.at(*q) for q in quad], shade(colour, tone))
        tones.append((quad, tone))
    chips = (
        (colour, 0.5),
        (shade(colour, 1.12), 0.2),
        (shade(colour, 0.8), 0.18),
        ((176, 136, 86), 0.06),
        (PAPER_BARK, 0.06),
    )
    for quad, tone in tones:
        corners = [f.at(*q) for q in quad]
        for _ in range(specks // max(1, len(tones) // 3) + 1):
            w = [rng.random() for _ in corners]
            total = sum(w)
            x = sum(c[0] * k for c, k in zip(corners, w, strict=True)) / total
            y = sum(c[1] * k for c, k in zip(corners, w, strict=True)) / total
            pick, acc = rng.random(), 0.0
            tint = colour
            for c, share in chips:
                acc += share
                if pick <= acc:
                    tint = c
                    break
            r = rng.uniform(0.05, 0.1) * M
            p.blob(
                x - r * 1.5,
                y - r * 0.8,
                x + r * 1.5,
                y + r * 0.8,
                shade(tint, tone * rng.uniform(0.92, 1.06)),
            )


def _paper_barrow(p: Painter, f: Frame, u: float, v: float) -> None:
    """A wooden barrow standing on its legs and wheel, heaped with chips."""
    a = f.at
    tray = (128, 96, 66)
    for side in (-0.22, 0.22):
        _bar(p, a(u - 0.35, v + side, 0.38), a(u - 0.38, v + side, 0.0), 0.05 * M, (70, 56, 44))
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
        shade(tray, 0.78),
    )
    x, y = a(u - 0.07, v, 0.62)
    p.blob(x - 0.55 * M, y - 0.3 * M, x + 0.55 * M, y + 0.18 * M, PAPER_CHIPS)
    p.blob(x - 0.35 * M, y - 0.26 * M, x + 0.1 * M, y - 0.06 * M, shade(PAPER_CHIPS, 1.1))
    x, y = a(u + 0.52, v, 0.2)
    r = 0.2 * M
    p.ellipse(x - r * 0.9, y - r, x + r * 0.9, y + r, (52, 46, 42))
    for side in (-0.24, 0.24):
        _bar(
            p,
            a(u - 0.5, v + side, 0.56),
            a(u - 1.15, v + side * 1.1, 0.66),
            0.05 * M,
            (110, 82, 54),
        )


def _paper_reel(
    p: Painter, f: Frame, at: Vec, r: float, long: float, axis: str = "z", tint: float = 1.0
) -> None:
    """A reel of white paper `r` round and `long` across standing on its end at `at` (axis z) or
    lying along u or v: the paper wound round a brown core, its turns showing as faint rings on
    the end turned to the eye."""
    u, v, z = at
    if axis == "z":
        a, b = (u, v, z), (u, v, z + long)
        e1, e2 = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)
        end = b
    elif axis == "u":
        a, b = (u, v, z + r), (u + long, v, z + r)
        e1, e2 = (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)
        end = b
    else:
        a, b = (u, v + long, z + r), (u, v, z + r)
        e1, e2 = (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)
        end = b
    white = shade(PAPER_WHITE, tint)
    _cylinder(p, f, a, b, r, white, cap=white, steps=18, gloss=0.06)

    def ring(radius: float) -> list[Point]:
        return [
            f.at(
                end[0] + radius * (e1[0] * math.cos(t) + e2[0] * math.sin(t)),
                end[1] + radius * (e1[1] * math.cos(t) + e2[1] * math.sin(t)),
                end[2] + radius * (e1[2] * math.cos(t) + e2[2] * math.sin(t)),
            )
            for t in np.linspace(0, 2 * math.pi, 17)
        ]

    for k, radius in enumerate((r * 0.72, r * 0.48)):
        points = ring(radius)
        for q0, q1 in pairwise(points):
            _bar(p, q0, q1, 0.025 * M, shade(white, 0.86 - 0.04 * k))
    p.polygon(ring(r * 0.2), PAPER_CORE)
    p.polygon(ring(r * 0.09), (40, 32, 28))


def _paper_ream(p: Painter, f: Frame, u: float, v: float, z: float, along_u: bool = True) -> None:
    """A bundle of reams wrapped in buff paper and tied with string, 0.6 by 0.45 m and 0.3 high."""
    a, b = (0.6, 0.45) if along_u else (0.45, 0.6)
    at = _straight(u, v, z)
    _block(p, f, at, (0, a), (-b, 0), (0, 0.3), PAPER_WRAP, shade(PAPER_WRAP, 1.12), 0.72)
    _rod3(p, f, (u + a / 2, v, z), (u + a / 2, v, z + 0.3), 0.03, PAPER_STRING)
    _rod3(p, f, (u + a / 2, v, z + 0.3), (u + a / 2, v + b, z + 0.3), 0.03, PAPER_STRING)
    _rod3(p, f, (u + a, v, z + 0.15), (u + a, v + b, z + 0.15), 0.03, PAPER_STRING)
    _rod3(p, f, (u, v, z + 0.15), (u + a, v, z + 0.15), 0.03, PAPER_STRING)


def _paper_ream_stack(
    p: Painter, f: Frame, u: float, v: float, z: float, cols: int, rows: int, high: int
) -> None:
    """Bundles of reams stacked `high` deep in a block of `cols` along u by `rows` along v."""
    for h in range(high):
        for r in reversed(range(rows)):
            for c in range(cols):
                if h == high - 1 and (c + r) % 3 == 2:
                    continue
                _paper_ream(p, f, u + c * 0.62, v + r * 0.47 + 0.45, z + h * 0.31)


def _paper_person(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    coat: RGB,
    legs: RGB = (60, 58, 66),
    cap: RGB | None = (64, 60, 58),
    carry: bool = False,
    z: float = 0.0,
    shovel: bool = False,
) -> None:
    """A mill hand 1.75 m tall standing at (u, v): trousers, a shirt or coat lit on the left, bare
    forearms, a face and a flat cap, a bundle of reams held at the chest if `carry` or a shovel
    dug into the chips if `shovel`."""
    x, y = f.at(u, v, z)
    if shovel:
        _bar(p, (x - 0.9 * M, y + 0.05 * M), (x + 0.15 * M, y - 1.2 * M), 0.07 * M, (150, 116, 78))
        p.polygon(
            [
                (x - 1.05 * M, y + 0.1 * M),
                (x - 0.7 * M, y + 0.12 * M),
                (x - 0.78 * M, y - 0.2 * M),
                (x - 1.08 * M, y - 0.2 * M),
            ],
            (110, 112, 118),
        )
    _bar(p, (x - 0.1 * M, y), (x - 0.1 * M, y - 0.82 * M), 0.16 * M, shade(legs, 0.9))
    _bar(p, (x + 0.1 * M, y), (x + 0.1 * M, y - 0.82 * M), 0.16 * M, shade(legs, 0.72))
    body = [(-0.24, 0.78), (0.24, 0.78), (0.22, 1.46), (-0.22, 1.46)]
    p.polygon([(x + a * M, y - b * M) for a, b in body], coat)
    dark = [(0.05, 0.78), (0.24, 0.78), (0.22, 1.46), (0.05, 1.46)]
    p.polygon([(x + a * M, y - b * M) for a, b in dark], shade(coat, 0.76))
    if carry:
        _bar(p, (x - 0.24 * M, y - 1.4 * M), (x - 0.05 * M, y - 1.12 * M), 0.12 * M, coat)
        p.polygon(
            [
                (x - 0.3 * M, y - 1.06 * M),
                (x + 0.32 * M, y - 1.06 * M),
                (x + 0.32 * M, y - 1.34 * M),
                (x - 0.3 * M, y - 1.34 * M),
            ],
            PAPER_WRAP,
        )
        _bar(p, (x, y - 1.06 * M), (x, y - 1.34 * M), 0.03 * M, PAPER_STRING)
    else:
        _bar(p, (x - 0.27 * M, y - 1.42 * M), (x - 0.3 * M, y - 0.86 * M), 0.11 * M, coat)
        _bar(
            p,
            (x + 0.27 * M, y - 1.42 * M),
            (x + 0.3 * M, y - 0.86 * M),
            0.11 * M,
            shade(coat, 0.76),
        )
    p.blob(x - 0.12 * M, y - 1.72 * M, x + 0.12 * M, y - 1.45 * M, PAPER_SKIN)
    if cap is not None:
        p.blob(x - 0.15 * M, y - 1.8 * M, x + 0.17 * M, y - 1.64 * M, cap)


def _paper_smoke(p: Painter, start: Point, size: float, colour: RGB = PAPER_SMOKE) -> None:
    """A wisp of smoke or steam rising to the right from `start`, `size` metres round at first."""
    x, y = start
    blobs = [
        (x + (dx - r) * M, y + (dy - r) * M, x + (dx + r) * M, y + (dy + r) * M)
        for dx, dy, r in ((0.0, -0.3, size), (0.6, -1.2, size * 1.35), (1.5, -2.3, size * 1.7))
    ]
    p.soft(blobs, colour, 0.75, 0.25)


def _paper_wheel(
    p: Painter,
    f: Frame,
    u: float,
    v: tuple[float, float],
    z: float,
    r: float,
    floor: float,
    floats: int = 24,
) -> None:
    """A breastshot water wheel of timber `r` round turning on an iron axle `z` up at `u` along
    the race, between `v` (near, far): its two shrouds and their arms, the floats between them
    dark with wet, a hub of iron, everything under `floor` hidden."""
    v0, v1 = v
    wood = PAPER_TIMBER
    wet = shade(wood, 0.7)

    def rim(vv: float, colour: RGB) -> None:
        turns = np.linspace(0, 2 * math.pi, 37)
        for t0, t1 in pairwise(turns):
            quad = [
                (u + r * 0.8 * math.cos(t0), vv, z + r * 0.8 * math.sin(t0)),
                (u + r * math.cos(t0), vv, z + r * math.sin(t0)),
                (u + r * math.cos(t1), vv, z + r * math.sin(t1)),
                (u + r * 0.8 * math.cos(t1), vv, z + r * 0.8 * math.sin(t1)),
            ]
            low = min(q[2] for q in quad) < z - r * 0.5
            _paper_poly(p, f, quad, shade(colour, 0.8 if low else 1.0), floor)
        for t in np.linspace(0, 2 * math.pi, floats + 1)[:-1]:
            a = (u + r * 0.8 * math.cos(t), vv - 0.01, z + r * 0.8 * math.sin(t))
            b = (u + r * math.cos(t), vv - 0.01, z + r * math.sin(t))
            _paper_rod(p, f, a, b, 0.035, shade(colour, 0.6), floor)

    def arms(vv: float, colour: RGB) -> None:
        for k in range(8):
            t = math.pi * k / 4 + 0.2
            a = (u, vv, z)
            b = (u + r * 0.82 * math.cos(t), vv, z + r * 0.82 * math.sin(t))
            _paper_rod(p, f, a, b, 0.17, colour, floor)
            _paper_rod(p, f, a, b, 0.05, shade(colour, 1.2), floor)

    rim(v1, shade(wood, 0.8))
    arms(v1, shade(wood, 0.7))
    _paper_rod(p, f, (u, v1, z), (u, v0, z), 0.3, PAPER_IRON, floor)
    planks = []
    for t in np.linspace(0, 2 * math.pi, floats + 1)[:-1]:
        c, s = math.cos(t), math.sin(t)
        lean = 0.25
        quad = [
            (u + r * 0.66 * c, v0 + 0.05, z + r * 0.66 * s),
            (
                u + r * 1.0 * math.cos(t + lean * 0.3),
                v0 + 0.05,
                z + r * 1.0 * math.sin(t + lean * 0.3),
            ),
            (
                u + r * 1.0 * math.cos(t + lean * 0.3),
                v1 - 0.05,
                z + r * 1.0 * math.sin(t + lean * 0.3),
            ),
            (u + r * 0.66 * c, v1 - 0.05, z + r * 0.66 * s),
        ]
        depth = sum(_dot(q, _towards()) for q in quad) / 4
        planks.append((depth, quad, s))
    for _, quad, s in sorted(planks, key=lambda item: item[0]):
        shown = _paper_clip(quad, floor)
        if len(shown) >= 3:
            _face(p, f, shown, wet if s < -0.2 else wood, 0.7)
    rim(v0, wood)
    arms(v0, wood)
    hub = [
        (u + 0.42 * math.cos(t), v0 - 0.08, z + 0.42 * math.sin(t))
        for t in np.linspace(0, 2 * math.pi, 13)[:-1]
    ]
    _paper_poly(p, f, hub, PAPER_IRON, floor)
    _paper_poly(
        p,
        f,
        [(u + 0.16 * math.cos(t), v0 - 0.12, z + 0.16 * math.sin(t)) for t in np.linspace(0, 6, 9)],
        shade(PAPER_IRON, 1.5),
        floor,
    )


def _paper_drips(
    p: Painter, f: Frame, u: float, v: tuple[float, float], z: float, r: float, water: float
) -> None:
    """Water streaming off the floats as they rise out of the race on the wheel's far side."""
    v0, v1 = v
    for k, t in enumerate(np.linspace(-0.9, 0.5, 7)):
        a = u - r * math.cos(t) * 0.98
        top = z + r * math.sin(t)
        if top <= water:
            continue
        vv = v0 + (v1 - v0) * (0.25 + 0.5 * (k % 2))
        _rod3(p, f, (a, vv, top), (a - 0.05, vv, water + 0.05), 0.06, PAPER_FOAM)


def _paper_dray(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    load: Callable[[Painter, Frame], None],
    coat: RGB = (132, 84, 54),
) -> None:
    """A flat dray of the mill standing back along v from (u, v), its horse in the shafts facing
    the way out (-v), and `load` drawn on its bed 1.12 m up."""
    at = _across(u, v)
    body = (78, 92, 104)
    for a in (0.7, 2.7):
        _lux_wheel(p, f, at, a, -0.75, 0.5 if a < 1 else 0.42, body)
    _block(p, f, at, (0.0, 3.4), (-0.72, 0.72), (0.9, 1.08), body, shade(body, 1.2), 0.7)
    _block(
        p, f, at, (0.0, 3.4), (-0.72, 0.72), (1.08, 1.12), shade(body, 1.3), (176, 150, 112), None
    )
    load(p, f)
    for side in (-0.45, 0.45):
        _rod3(p, f, at(3.3, side, 1.0), at(5.6, side * 0.85, 1.2), 0.07, (70, 56, 44))
    _lux_horse(p, f, _across(u, v - 4.9), coat, (44, 34, 30))
    for a in (0.7, 2.7):
        _lux_wheel(p, f, at, a, 0.75, 0.5 if a < 1 else 0.42, body)


def _across(u: float, v: float, z: float = 0.0) -> Callable[[float, float, float], Vec]:
    """Local metres running out towards the lit side from (u, v, z): `a` along -v, `s` towards the
    viewer (+u)."""
    return lambda a, s, h: (u + s, v - a, z + h)


def _paper_shadow(
    p: Painter, f: Frame, corners: list[tuple[float, float]], k: float = 0.22
) -> None:
    """A soft shadow over the ground inside `corners` (u, v)."""
    p.glaze([f.at(u, v) for u, v in corners], (24, 30, 20), k)


# The country paper mill.

MILL = (0.0, 12.0, 0.0, 9.0)
MILL_STONE = 6.4
MILL_EAVES = 9.4
MILL_RISE = 3.8
RACE_V = (-3.4, -0.4)
RACE_Z = -0.7
WHEEL_U, WHEEL_Z, WHEEL_R = 4.6, 1.25, 2.35
WHEEL_V = (-1.75, -0.6)


def _paper_mill_block(
    p: Painter,
    f: Frame,
    block: tuple[float, float, float, float],
    stone: float,
    eaves: float,
    rise: float,
    rng: random.Random,
    bays: int,
    sheets: tuple[int, ...],
    doors: list[tuple[float, float, float]],
    gable_doors: bool = True,
    tiers: int = 1,
) -> tuple[Face, Face]:
    """A mill of pale stone on `block` (u0, u1, v0, v1): stone storeys up to `stone`, a drying loft
    of louvres over them up to `eaves`, a slate roof `rise` high with its gable at the shaded end,
    small-paned windows in rows and loading doors stacked up the gable under a hoist."""
    u0, u1, v0, v1 = block
    long, deep = u1 - u0, v1 - v0
    front, back = _paper_roof(p, f, block, eaves, rise, PAPER_SLATE, rng, "back")
    lit, side = _hall(p, f, block, 0, stone, PAPER_STONE, None)
    _paper_stonework(p, lit, 0, long, 0, stone, PAPER_STONE, rng)
    _paper_stonework(p, side, 0, deep, 0, stone, PAPER_STONE, rng)
    _paper_quoins(p, lit, 0, 0, stone, True)
    _paper_quoins(p, lit, long, 0, stone, False)
    _paper_quoins(p, side, 0, 0, stone, True)
    _ledge(p, lit, 0, long, 0.5, 0.08, 0.1, shade(PAPER_STONE, 0.9))
    _ledge(p, side, 0, deep, 0.5, 0.08, 0.1, shade(PAPER_STONE, 0.9))
    _hall(p, f, block, stone, eaves, PAPER_TAR, None)
    tier = (eaves - stone) / tiers
    for k in range(tiers):
        z0, z1 = stone + tier * k, stone + tier * (k + 1)
        shown = tuple((b + k * 2) % bays for b in sheets)
        _paper_louvres(p, lit, 0, long, z0, z1, bays, shown)
        _paper_louvres(p, side, 0, deep, z0, z1, max(2, round(deep / 2.4)), ())
    floors = [(0.9, 2.3), (3.7, 5.3)] if stone < 7 else [(0.9, 2.3), (3.6, 5.0), (6.3, 7.7)]
    gap = long / bays
    for b in range(bays):
        s = gap * (b + 0.5)
        if any(abs(s - ds) < dw / 2 + 0.6 for ds, dw, _ in doors):
            floors_here = floors[1:]
        else:
            floors_here = floors
        for k, (z0, z1) in enumerate(floors_here):
            _paper_window(p, lit, s, z0, z1, 1.0, PAPER_STONE, lit=(b * 3 + k) % 5 == 1)
    for ds, dw, dt in doors:
        _paper_door(p, lit, ds, dw, 0.15, dt, PAPER_STONE, leaves=1)
    mid = deep / 2
    if gable_doors:
        _paper_door(p, side, mid, 2.4, 0.15, 3.0, PAPER_STONE, ajar=True)
        _paper_door(p, side, mid, 1.2, floors[-1][0] - 0.4, 1.9, PAPER_STONE)
        for s in (mid - 2.6, mid + 2.6):
            for z0, z1 in floors:
                _paper_window(p, side, s, z0, z1, 0.9, PAPER_STONE)
    apex = eaves + rise
    gable = [side.at(-0.02, eaves), side.at(deep + 0.02, eaves), side.at(mid, apex)]
    p.polygon(gable, side.tone(PAPER_TAR))

    def top(s: float) -> float:
        return eaves + rise * (1 - abs(s - mid) / mid)

    _paper_louvres(p, side, 0.3, deep - 0.3, eaves, apex, 3, (), top=top)
    _paper_verge(p, f, front, back, PAPER_SLATE, PAPER_FRAME)
    _roof_plane(p, f, front, PAPER_SLATE, "slate", rng)
    _caps(p, f, front, shade(PAPER_SLATE, 0.9))
    _paper_gutter(p, f, front)
    return lit, side


def _paper_lucam(
    p: Painter, f: Frame, u: float, v: float, z0: float, z1: float, drop: float
) -> None:
    """A lucam jutting from the gable at `u` over the loading doors: a hoist house of tarred boards
    from `z0` up to `z1` under its own little slate gable, its rope hanging `drop` down from the
    pulley in its open foot with a bundle of reams on the hook."""
    out, half = 1.3, 0.75
    at = _straight(0, 0)
    _block(p, f, at, (u, u + out), (-v - half, -v + half), (z0, z1), PAPER_TAR, None, 0.7)
    side = Face(f, u + out, v - half, False)
    lit = Face(f, u, v - half, True)
    z = z0 + 0.28
    while z < z1 - 0.05:
        _rod(p, side, (0.02, z), (2 * half - 0.02, z), 0.04, shade(PAPER_TAR, 1.45))
        _rod(p, lit, (0.02, z), (out - 0.02, z), 0.04, shade(PAPER_TAR, 1.6))
        z += 0.28
    _pane(p, side, half - 0.35, half + 0.35, z0 + 0.3, z0 + 1.2, (24, 22, 24))
    rise = 0.7
    ridge = z1 + rise
    e = 0.15
    back = [
        (u, v + half + e, z1 - 0.1),
        (u + out + e, v + half + e, z1 - 0.1),
        (u + out + e, v, ridge),
        (u, v, ridge),
    ]
    _face(p, f, back, shade(PAPER_SLATE, 0.7), 0.7)
    gable = [(u + out, v - half, z1), (u + out, v + half, z1), (u + out, v, ridge - 0.05)]
    _face(p, f, gable, PAPER_TAR, 0.8)
    front = [
        (u, v - half - e, z1 - 0.1),
        (u + out + e, v - half - e, z1 - 0.1),
        (u + out + e, v, ridge),
        (u, v, ridge),
    ]
    _face(p, f, front, PAPER_SLATE, 0.7)
    _rod3(p, f, (u + out + e, v - half - e, z1 - 0.1), (u + out + e, v, ridge), 0.12, PAPER_FRAME)
    _rod3(p, f, (u + out + e, v, ridge), (u + out + e, v + half + e, z1 - 0.1), 0.12, PAPER_FRAME)
    hook = u + out - 0.5
    _rod3(p, f, (hook, v, z0), (hook, v, z0 - drop), 0.045, (196, 176, 136))
    _paper_ream(p, f, hook - 0.3, v - 0.22, z0 - drop - 0.32)


def _paper_pulp_house(
    p: Painter, f: Frame, block: tuple[float, float, float, float], rng: random.Random
) -> None:
    """The low pulp house where the chips are boiled and beaten: rubble stone under a slate roof,
    a door and a window in its lit wall, and a stone stack for the vat fire smoking on its ridge."""
    u0, u1, v0, v1 = block
    eaves, rise = 3.4, 2.4
    front, _ = _paper_roof(
        p, f, block, eaves, rise, PAPER_SLATE, rng, "back", verge=0.3, end_verge=0.0
    )
    lit, _side = _hall(p, f, block, 0, eaves, PAPER_STONE, None)
    _paper_stonework(p, lit, 0, u1 - u0, 0, eaves, shade(PAPER_STONE, 0.95), rng)
    _paper_quoins(p, lit, 0, 0, eaves, True)
    _paper_door(p, lit, 1.6, 1.1, 0.1, 2.2, PAPER_STONE, leaves=1, ajar=True)
    _paper_window(p, lit, 3.9, 1.0, 2.4, 1.1, PAPER_STONE, lit=1)
    _roof_plane(p, f, front, PAPER_SLATE, "slate", rng)
    _caps(p, f, front, shade(PAPER_SLATE, 0.9))
    su, sv = u0 + 1.3, (v0 + v1) / 2
    ridge = eaves + rise
    _block(
        p,
        f,
        _straight(0, 0),
        (su - 0.45, su + 0.45),
        (-sv - 0.45, -sv + 0.45),
        (ridge - 1.0, ridge + 1.6),
        shade(PAPER_STONE, 0.92),
        shade(PAPER_STONE, 0.8),
        0.72,
    )
    _block(
        p,
        f,
        _straight(0, 0),
        (su - 0.55, su + 0.55),
        (-sv - 0.55, -sv + 0.55),
        (ridge + 1.6, ridge + 1.85),
        PAPER_DRESSING,
        PAPER_DRESSING,
        0.72,
    )
    for du in (-0.18, 0.18):
        _cylinder(
            p,
            f,
            (su + du, sv, ridge + 1.85),
            (su + du, sv, ridge + 2.3),
            0.13,
            (170, 96, 66),
            cap=(40, 32, 30),
            steps=8,
        )
    _paper_smoke(p, f.at(su, sv, ridge + 2.5), 0.45)


def _paper_footbridge(p: Painter, f: Frame, u: float, v: tuple[float, float]) -> None:
    """A plank footbridge over the race at `u` with a handrail on its far side."""
    v0, v1 = v
    at = _straight(0, 0)
    _block(
        p, f, at, (u - 0.6, u + 0.6), (-v1, -v0), (0.05, 0.22), (150, 120, 84), (170, 140, 100), 0.7
    )
    for k in range(1, 6):
        uu = u - 0.6 + 1.2 * k / 6
        _rod3(p, f, (uu, v0, 0.23), (uu, v1, 0.23), 0.02, (110, 86, 60))
    for vv in (v0 + 0.1, (v0 + v1) / 2, v1 - 0.1):
        _rod3(p, f, (u + 0.55, vv, 0.22), (u + 0.55, vv, 1.1), 0.08, PAPER_FRAME)
    _rod3(p, f, (u + 0.55, v0 + 0.1, 1.1), (u + 0.55, v1 - 0.1, 1.1), 0.08, PAPER_FRAME)


def _paper_race(
    p: Painter,
    f: Frame,
    u: tuple[float, float],
    v: tuple[float, float],
    z: float,
    rng: random.Random,
    wheels: list[float],
    wheel_v: tuple[float, float],
    wheel_z: float,
    wheel_r: float,
) -> None:
    """The mill race from `u[0]` to `u[1]`, `v` across, its water `z` down, seen into through its
    mouth in the ground: its stone sides, the water and the wheels at `wheels` along it turning in
    it, then the coping along its edges and the wheels standing up out of it."""
    u0, u1 = u
    v0, v1 = v
    window = [f.at(u0, v0), f.at(u1, v0), f.at(u1, v1), f.at(u0, v1)]
    with _seen_through(p, window):
        _paper_race_walls(p, f, u, v, z, rng)
        _paper_water(p, f, u, v, z, rng, churn=tuple(w + wheel_r * 0.3 for w in wheels))
        for w in wheels:
            _paper_wheel(p, f, w, wheel_v, wheel_z, wheel_r, z)
            _paper_drips(p, f, w, wheel_v, wheel_z, wheel_r, z)
            for _ in range(14):
                uu = w + rng.uniform(-0.3, 1.6)
                vv = rng.uniform(wheel_v[0] - 0.2, wheel_v[1] + 0.2)
                x, y = f.at(uu, vv, z)
                r = rng.uniform(0.1, 0.22) * M
                p.blob(x - r * 1.5, y - r * 0.7, x + r * 1.5, y + r * 0.7, PAPER_FOAM)
        _paper_sluice(p, f, u0 + 0.7, v, z, True)
    _paper_coping(p, f, (u0 - 0.45, u1), (v0 - 0.45, v0), rng)
    _paper_coping(p, f, (u0 - 0.45, u1), (v1, v1 + 0.4), rng)
    _paper_sluice(p, f, u0 + 0.7, v, z, False)
    for w in wheels:
        _paper_wheel(p, f, w, wheel_v, wheel_z, wheel_r, 0.0)
        _paper_drips(p, f, w, wheel_v, wheel_z, wheel_r, 0.0)


def paper_mill() -> Sprite:
    """A country paper mill by its race: two storeys of pale stone under a drying loft of white
    louvres, paper hanging white behind the opened bays, a slate roof, a timber water wheel turning
    in the stone-lined race at its foot with the water foaming white below it, a footbridge to its
    door, a low pulp house with its vat fire smoking, a hoist over the loading doors in its gable
    lowering a bundle of reams to a dray loaded with reels of white paper, a heap of pale wood
    chips behind and mill hands at work."""
    rng = random.Random(1851)
    p, f = _paper_canvas(64, 56, (32, 38), (7.0, 2.5))
    _, u1, v0, v1 = MILL
    grounds.lay_ground(
        p, f, [(11.6, 0.4), (17.4, -1.0), (19.0, 2.4), (18.0, 6.6), (12.0, 7.4)], "setts", seed=3
    )
    grounds.lay_ground(p, f, [(13.0, 6.4), (17.4, 6.0), (17.2, 9.0), (13.2, 10.4)], "earth", seed=5)
    _paper_heap(p, f, (15.4, 8.5), (1.9, 1.5), 2.2, PAPER_CHIPS, rng)
    _paper_barrow(p, f, 16.6, 5.6)
    _paper_person(p, f, 17.4, 7.6, (176, 164, 140), shovel=True)
    _paper_pulp_house(p, f, (-4.8, 0.0, 0.6, 5.0), rng)
    _paper_shadow(p, f, [(u1, v0), (u1 + 1.6, v0 + 0.6), (u1 + 1.6, v1 + 0.8), (u1, v1)], 0.18)
    _paper_mill_block(
        p, f, MILL, MILL_STONE, MILL_EAVES, MILL_RISE, rng, 5, (1, 3), [(9.8, 1.1, 2.3)]
    )
    _paper_lucam(p, f, u1, (v0 + v1) / 2, MILL_EAVES - 0.2, MILL_EAVES + 1.7, 7.0)
    _paper_race(p, f, (-3.0, 13.0), RACE_V, RACE_Z, rng, [WHEEL_U], WHEEL_V, WHEEL_Z, WHEEL_R)
    _paper_footbridge(p, f, 9.8, (RACE_V[0] - 0.45, RACE_V[1]))
    for k, (uu, vv) in enumerate(((12.8, 6.2), (13.6, 6.7), (12.9, 7.2))):
        _paper_reel(p, f, (uu, vv, 0), 0.5, 1.5, "z", 1.0 - 0.03 * k)

    def load(p: Painter, f: Frame) -> None:
        _paper_reel(p, f, (15.6, 3.0, 1.12), 0.5, 1.6, "v")
        _paper_ream_stack(p, f, 14.7, 0.4, 1.12, 2, 2, 2)

    _paper_dray(p, f, 15.6, 4.4, load, (146, 88, 52))
    _paper_person(p, f, 13.6, 4.2, (226, 222, 210), carry=True)
    _paper_person(p, f, 17.4, 1.6, (70, 84, 110))
    _paper_person(p, f, 7.4, -4.6, (150, 70, 52), cap=(50, 48, 46))
    return p.sprite()


# The big paper mill.

PAPER_DIGESTER: RGB = (86, 88, 96)
PAPER_BUFF: RGB = (206, 178, 128)


def _paper_roof_v(
    p: Painter,
    f: Frame,
    block: tuple[float, float, float, float],
    eave: float,
    rise: float,
    colour: RGB,
    rng: random.Random,
    part: str = "both",
    verge: float = 0.35,
) -> tuple[Slope, Slope]:
    """A slate roof with its ridge running back along v over `block`, its gable over the lit end:
    its slope turned away (back), or the slope over the shaded wall (front), or both."""
    u0, u1, v0, v1 = block
    wide = u1 - u0
    e = 0.4
    k = rise / (wide / 2)
    ze = eave - e * k
    long = v1 - v0 + 2 * verge
    top = ((0.0, wide / 2 + e), (long, wide / 2 + e))
    back = Slope((u0 - e, v1 + verge, ze), (0, -1), (1, 0), k, long, top)
    front = Slope((u1 + e, v0 - verge, ze), (0, 1), (-1, 0), k, long, top)
    if part in ("back", "both"):
        _roof_plane(p, f, back, shade(colour, 0.7), "slate", rng)
    if part in ("front", "both"):
        _roof_plane(p, f, front, shade(colour, 0.86), "slate", rng)
        _caps(p, f, front, shade(colour, 0.8))
    return front, back


def _paper_arched_window(
    p: Painter, face: Face, s: float, z0: float, z1: float, wide: float, lit: bool = False
) -> None:
    """A tall round-headed window of the machine hall `wide` across about `s` from `z0` to the
    crown of its arch `z1`: a ring of dressed voussoirs, a white iron frame in many small panes,
    the sky in its head and the glow of the machine room in its foot if `lit`."""
    r = wide / 2
    spring = z1 - r

    def arch(rad: float, base: float) -> list[Point]:
        head = [
            face.at(s - rad * math.cos(t), spring + rad * math.sin(t))
            for t in np.linspace(0, math.pi, 12)
        ]
        return [face.at(s - rad, base), *head, face.at(s + rad, base)]

    p.polygon(arch(r + 0.22, spring), face.tone(PAPER_DRESSING))
    for t in np.linspace(0.15, math.pi - 0.15, 6):
        _bar(
            p,
            face.at(s - r * math.cos(t), spring + r * math.sin(t)),
            face.at(s - (r + 0.22) * math.cos(t), spring + (r + 0.22) * math.sin(t)),
            0.03 * M,
            face.tone(shade(PAPER_DRESSING, 0.78)),
        )
    p.polygon(arch(r, z0), face.tone(PAPER_FRAME))
    p.polygon(arch(r - 0.08, z0 + 0.08), face.tone(PAPER_GLASS))
    if lit:
        _pane(
            p, face, s - r + 0.08, s + r - 0.08, z0 + 0.08, z0 + (spring - z0) * 0.4, (156, 124, 80)
        )
    p.polygon(
        [
            face.at(s - r + 0.1, spring + 0.3),
            face.at(s + r * 0.3, spring + r * 0.8),
            face.at(s - r + 0.1, spring - 1.1),
        ],
        face.tone(shade(PAPER_GLASS, 1.7)),
    )
    _rod(p, face, (s, z0 + 0.08), (s, spring + r - 0.1), 0.05, PAPER_FRAME)
    zz = z0 + 0.55
    while zz < spring:
        _rod(p, face, (s - r + 0.08, zz), (s + r - 0.08, zz), 0.04, PAPER_FRAME)
        zz += 0.55
    _ledge(p, face, s - r - 0.12, s + r + 0.12, z0, 0.14, 0.14, PAPER_DRESSING)


def _paper_lantern_v(
    p: Painter,
    f: Frame,
    cu: float,
    v: tuple[float, float],
    ridge: float,
    pitch: float,
    rng: random.Random,
    steam: tuple[float, ...] = (),
) -> None:
    """A louvred lantern along the ridge of a machine hall over `v`, letting the steam of the paper
    machine out: louvred sides and a louvred end under its own little slate roof, steam drifting
    from it at each of `steam` along it."""
    v0, v1 = v
    half, high, rise = 1.3, 1.5, 0.7
    base = ridge - half * pitch
    top = ridge + high - 0.3
    side = Face(f, cu + half, v0, False)
    end = Face(f, cu - half, v0, True)
    p.polygon(
        [
            f.at(cu - half, v0, base),
            f.at(cu, v0, ridge),
            f.at(cu + half, v0, base),
            f.at(cu + half, v0, top),
            f.at(cu, v0, top + rise),
            f.at(cu - half, v0, top),
        ],
        end.tone(PAPER_TAR),
    )
    _paper_louvres(p, end, 0.25, 2 * half - 0.25, ridge, top, 1)
    _pane(p, side, 0, v1 - v0, base, top, PAPER_TAR)
    _paper_louvres(p, side, 0, v1 - v0, base, top, max(2, round((v1 - v0) / 2.2)))
    _paper_roof_v(p, f, (cu - half, cu + half, v0, v1), top, rise, PAPER_SLATE, rng, verge=0.3)
    for s in steam:
        _paper_smoke(p, f.at(cu + 0.4, v0 + s, top + 0.8), 0.7, PAPER_STEAM)


def _paper_machine_hall(
    p: Painter,
    f: Frame,
    block: tuple[float, float, float, float],
    eaves: float,
    rise: float,
    rng: random.Random,
    steam: tuple[float, ...],
    door: bool = True,
) -> None:
    """The machine hall of the Fourdrinier paper machine running back along v over `block`: pale
    stone under a slate roof with a louvred lantern along its ridge venting steam, tall round-headed
    windows down its long side, and in its lit gable the great door where the reels come out, a
    round window over it."""
    u0, u1, v0, v1 = block
    wide, long = u1 - u0, v1 - v0
    front, back = _paper_roof_v(p, f, block, eaves, rise, PAPER_SLATE, rng, "back")
    lit, side = _hall(p, f, block, 0, eaves, PAPER_STONE, None)
    _paper_stonework(p, lit, 0, wide, 0, eaves, PAPER_STONE, rng)
    _paper_stonework(p, side, 0, long, 0, eaves, PAPER_STONE, rng)
    for face, length in ((lit, wide), (side, long)):
        _paper_quoins(p, face, 0, 0, eaves, True)
        _paper_quoins(p, face, length, 0, eaves, False)
        _ledge(p, face, 0, length, 0.6, 0.08, 0.1, shade(PAPER_STONE, 0.9))
    count = max(2, round(long / 3.4))
    for k in range(count):
        s = long * (k + 0.5) / count
        _paper_arched_window(p, side, s, 1.1, eaves - 0.7, 1.5, lit=k % 3 == 1)
    apex = eaves + rise
    mid = wide / 2
    p.polygon(
        [lit.at(-0.02, eaves), lit.at(wide + 0.02, eaves), lit.at(mid, apex)], lit.tone(PAPER_STONE)
    )

    def gable_top(s: float) -> float:
        return eaves + rise * (1 - abs(s - mid) / mid)

    _paper_stonework(p, lit, 0, wide, eaves, apex, PAPER_STONE, rng, top=gable_top)
    if door:
        _paper_door(p, lit, mid, 3.0, 0.1, 3.6, PAPER_STONE, ajar=True)
        with _seen_through(
            p,
            [
                lit.at(mid - 1.5, 0.1),
                lit.at(mid + 1.5, 0.1),
                lit.at(mid + 1.5, 3.7),
                lit.at(mid - 1.5, 3.7),
            ],
        ):
            _paper_reel(p, f, (u0 + mid - 0.9, v0 + 0.6, 0.0), 0.55, 1.8, "u", 0.92)
    for s in (mid - 3.0, mid + 3.0):
        _paper_arched_window(p, lit, s, 1.1, eaves - 0.7, 1.3)
    ox, oy = lit.at(mid, eaves + rise * 0.42)
    q = 0.75 * M
    p.ellipse(ox - q * 1.35, oy - q * 1.35, ox + q * 1.35, oy + q * 1.35, lit.tone(PAPER_DRESSING))
    p.ellipse(ox - q, oy - q, ox + q, oy + q, lit.tone(PAPER_FRAME))
    p.ellipse(ox - q * 0.82, oy - q * 0.82, ox + q * 0.82, oy + q * 0.82, lit.tone(PAPER_GLASS))
    _bar(p, (ox - q * 0.8, oy), (ox + q * 0.8, oy), 0.05 * M, PAPER_FRAME)
    _bar(p, (ox, oy - q * 0.8), (ox, oy + q * 0.8), 0.05 * M, PAPER_FRAME)
    _strip(p, f, back, back.length - 0.36, back.length, shade(PAPER_SLATE, 0.62))
    _roof_plane(p, f, front, shade(PAPER_SLATE, 0.86), "slate", rng)
    _caps(p, f, front, shade(PAPER_SLATE, 0.8))
    apex_at = lit.at(mid, apex + 0.25, 0.1)
    for s in (-0.25, wide + 0.25):
        foot = lit.at(s, eaves - 0.1, 0.1)
        _bar(p, foot, apex_at, 0.42 * M, lit.tone(shade(PAPER_DRESSING, 0.92)))
        _bar(
            p,
            (foot[0], foot[1] - 0.12 * M),
            (apex_at[0], apex_at[1] - 0.12 * M),
            0.12 * M,
            PAPER_DRESSING,
        )
    for s in (0.3, wide - 0.3):
        _hall(
            p,
            f,
            lit.jut(s - 0.3, s + 0.3, 0.2),
            eaves - 0.55,
            eaves,
            PAPER_DRESSING,
            PAPER_DRESSING,
        )
    bx, by = lit.at(mid, apex + 0.9, 0.1)
    q = 0.38 * M
    _hall(
        p,
        f,
        lit.jut(mid - 0.3, mid + 0.3, 0.4),
        apex + 0.1,
        apex + 0.5,
        PAPER_DRESSING,
        PAPER_DRESSING,
    )
    p.ellipse(bx - q, by - q, bx + q, by + q, PAPER_DRESSING)
    _paper_lantern_v(p, f, (u0 + u1) / 2, (v0 + 2.5, v1 - 2.5), apex, rise / mid, rng, steam)


def _paper_ring(
    p: Painter, f: Frame, u: float, v: float, z: float, r: float, wide: float, colour: RGB
) -> None:
    """A band round an upright round body `r` round at `z`, on the half turned to the eye."""
    points = [
        (u + r * math.cos(t), v + r * math.sin(t), z)
        for t in np.linspace(-math.pi * 0.75, math.pi * 0.25, 16)
    ]
    for a, b in pairwise(points):
        _rod3(p, f, a, b, wide, colour)


def _paper_digester(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    r: float,
    tall: float,
    legs: float = 2.6,
    goose: bool = True,
) -> None:
    """A pulp digester: a riveted iron boiler `r` round and `tall` high on four cast-iron legs,
    a cone under it down to its blow valve and the pipe that blows the cooked pulp away, seams of
    rivets round it, streaks of rust, and a domed head with a flanged manhole cover and a
    gooseneck relief pipe."""
    iron = PAPER_DIGESTER
    feet = [math.pi / 4 + math.pi / 2 * k for k in range(4)]
    front = [t for t in feet if _dot((math.cos(t), math.sin(t), 0), _towards()) > 0]
    back = [t for t in feet if t not in front]

    def leg(t: float) -> None:
        a = (u + r * 0.82 * math.cos(t), v + r * 0.82 * math.sin(t))
        _rod3(p, f, (*a, 0), (*a, legs + 0.3), 0.26, shade(PAPER_IRON, 1.1))
        _rod3(p, f, (a[0], a[1], 0), (a[0], a[1], 0.25), 0.42, shade(PAPER_IRON, 0.9))

    for t in back:
        leg(t)
    _cylinder(p, f, (u, v, legs - 1.5), (u, v, legs), 0.32, iron, r1=r, steps=18, gloss=0.1)
    _rod3(p, f, (u, v, legs - 1.5), (u, v, 0.6), 0.36, PAPER_IRON)
    _rod3(p, f, (u, v, 0.6), (u + 1.4, v - 0.3, 0.6), 0.36, PAPER_IRON)
    for t in front:
        leg(t)
    head = legs + tall - r * 0.7
    _cylinder(p, f, (u, v, legs), (u, v, head), r, iron, steps=22, gloss=0.14)
    for k in range(6):
        z0 = head + r * 0.7 * math.sin(math.pi / 2 * k / 6)
        z1 = head + r * 0.7 * math.sin(math.pi / 2 * (k + 1) / 6)
        r0 = r * math.cos(math.pi / 2 * k / 6)
        r1 = r * math.cos(math.pi / 2 * (k + 1) / 6)
        _cylinder(
            p,
            f,
            (u, v, z0),
            (u, v, z1),
            max(r0, 0.05),
            iron,
            r1=max(r1, 0.05),
            steps=22,
            gloss=0.14,
        )
    seam = legs + 0.25
    while seam < head:
        _paper_ring(p, f, u, v, seam, r * 1.01, 0.09, shade(iron, 1.3))
        _paper_ring(p, f, u, v, seam - 0.08, r * 1.01, 0.04, shade(iron, 0.62))
        seam += 1.3
    rng = random.Random(round(u * 13 + v * 7))
    for _ in range(5):
        t = rng.uniform(-math.pi * 0.7, math.pi * 0.15)
        top = rng.uniform(legs + 1.5, head)
        a = (u + r * 1.02 * math.cos(t), v + r * 1.02 * math.sin(t), top)
        _rod3(
            p, f, a, (a[0], a[1], max(legs + 0.2, top - rng.uniform(1.0, 3.2))), 0.1, (122, 80, 56)
        )
    crown = legs + tall
    _cylinder(p, f, (u, v, crown - 0.15), (u, v, crown + 0.2), 0.55, shade(iron, 0.9), steps=12)
    _cylinder(p, f, (u, v, crown + 0.2), (u, v, crown + 0.32), 0.7, shade(iron, 1.15), steps=12)
    if goose:
        neck = [
            (u + 0.9, v, crown - 0.2),
            (u + 0.9, v, crown + 1.0),
            (u + 1.2, v, crown + 1.35),
            (u + 1.7, v, crown + 1.35),
            (u + 2.0, v, crown + 1.0),
        ]
        for a, b in pairwise(neck):
            _rod3(p, f, a, b, 0.22, PAPER_IRON)


def _paper_walkway(
    p: Painter, f: Frame, u: tuple[float, float], v: tuple[float, float], z: float
) -> None:
    """An iron walkway along the digesters' heads `z` up over `u` by `v`: a deck of planks on iron
    posts, a handrail along its open side and a ladder up to it."""
    (u0, u1), (v0, v1) = u, v
    for uu in np.linspace(u0 + 0.1, u1 - 0.1, 4):
        _rod3(p, f, (uu, v0 + 0.1, 0), (uu, v0 + 0.1, z), 0.14, PAPER_IRON)
    _block(
        p,
        f,
        _straight(0, 0),
        (u0, u1),
        (-v1, -v0),
        (z - 0.16, z),
        (120, 98, 74),
        (146, 120, 90),
        0.7,
    )
    rail = shade(PAPER_IRON, 1.5)
    _rod3(p, f, (u0, v0, z + 1.0), (u1, v0, z + 1.0), 0.07, rail)
    _rod3(p, f, (u0, v0, z + 0.5), (u1, v0, z + 0.5), 0.05, rail)
    for uu in np.arange(u0, u1 + 0.01, 1.1):
        _rod3(p, f, (uu, v0, z), (uu, v0, z + 1.0), 0.06, rail)
    lu = u1 + 0.15
    for side in (v0 + 0.25, v0 + 0.75):
        _rod3(p, f, (lu, side, 0), (lu, side, z + 1.0), 0.06, PAPER_IRON)
    zz = 0.3
    while zz < z:
        _rod3(p, f, (lu, v0 + 0.25, zz), (lu, v0 + 0.75, zz), 0.04, PAPER_IRON)
        zz += 0.35


def _paper_stack(
    p: Painter, f: Frame, u: float, v: float, tall: float, r0: float, r1: float, smoke: float
) -> None:
    """The boiler stack of the mill: a round shaft of buff brick tapering from `r0` to `r1` on a
    square stone plinth with a moulded cap, iron bands round it, a band of dark brick under its
    crown, a white stone cornice corbelled out and a black iron cap, smoke drifting from it."""
    at = _straight(0, 0)
    base = 3.0
    w = r0 + 0.45
    _block(p, f, at, (u - w, u + w), (-v - w, -v + w), (0, base), PAPER_STONE, PAPER_DRESSING, 0.72)
    _block(
        p,
        f,
        at,
        (u - w - 0.15, u + w + 0.15),
        (-v - w - 0.15, -v + w + 0.15),
        (0, 0.5),
        shade(PAPER_STONE, 0.9),
        None,
        0.72,
    )
    _block(
        p,
        f,
        at,
        (u - w - 0.15, u + w + 0.15),
        (-v - w - 0.15, -v + w + 0.15),
        (base, base + 0.3),
        PAPER_DRESSING,
        PAPER_DRESSING,
        0.72,
    )
    crown = tall - 2.2

    def radius(z: float) -> float:
        return r0 + (r1 - r0) * (z - base) / (crown - base)

    _cylinder(p, f, (u, v, base + 0.3), (u, v, crown), r0, PAPER_BUFF, r1=r1, steps=20, gloss=0.08)
    z = base + 0.8
    while z < crown - 0.2:
        rr = radius(z) * 1.005
        points = [
            (u + rr * math.cos(t), v + rr * math.sin(t), z) for t in np.linspace(-2.2, 0.9, 12)
        ]
        for q0, q1 in pairwise(points):
            _rod3(p, f, q0, q1, 0.025, shade(PAPER_BUFF, 0.92))
        z += 0.5
    for zb in (base + (crown - base) * 0.33, base + (crown - base) * 0.66):
        _paper_ring(p, f, u, v, zb, radius(zb) * 1.03, 0.13, PAPER_IRON)
    _cylinder(
        p,
        f,
        (u, v, crown - 1.6),
        (u, v, crown),
        radius(crown - 1.6) * 1.01,
        (78, 62, 58),
        r1=r1 * 1.01,
        steps=20,
    )
    _paper_ring(p, f, u, v, crown - 0.8, r1 * 1.03, 0.1, PAPER_BUFF)
    _cylinder(p, f, (u, v, crown), (u, v, crown + 0.35), r1, PAPER_DRESSING, r1=r1 + 0.22, steps=20)
    _cylinder(p, f, (u, v, crown + 0.35), (u, v, crown + 0.75), r1 + 0.22, PAPER_DRESSING, steps=20)
    _cylinder(p, f, (u, v, crown + 0.75), (u, v, tall - 0.5), r1 + 0.05, PAPER_BUFF, steps=20)
    _cylinder(
        p, f, (u, v, tall - 0.5), (u, v, tall), r1 + 0.16, (52, 50, 52), cap=(24, 22, 24), steps=20
    )
    x, y = f.at(u + 0.2, v, tall + 0.6)
    blobs = [
        (x + (dx - rr) * M, y + (dy - rr) * M, x + (dx + rr) * M, y + (dy + rr) * M)
        for dx, dy, rr in ((0.2, -0.5, smoke), (1.4, -1.9, smoke * 1.3), (3.0, -3.3, smoke * 1.6))
    ]
    p.soft(blobs, (196, 194, 194), 0.8, 0.25)


BIG_MILL = (0.0, 18.0, 0.0, 10.0)
BIG_HALL = (21.0, 31.0, -1.0, 14.5)


def big_paper_mill() -> Sprite:
    """A grown paper mill: the stone mill with its drying loft of white louvres and its wheel
    turning in the race, beside it a machine hall 15.5 m long for a Fourdrinier paper machine
    under a louvred lantern venting steam, reels of paper coming out of its gable door and a dray
    loading them at its side, two riveted pulp digesters on their staging behind the mill, a buff
    brick boiler stack smoking between the mill and the hall and a heap of pale wood chips by the
    hall."""
    rng = random.Random(1871)
    p, f = _paper_canvas(84, 80, (42, 52), (16.0, 4.5))
    _, u1, v0, v1 = BIG_MILL
    grounds.lay_ground(
        p,
        f,
        [(19.4, -3.9), (31.6, -3.9), (33.8, -1.6), (33.8, 6.8), (21.0, 6.8), (19.4, 0.0)],
        "setts",
        seed=11,
    )
    grounds.lay_ground(
        p, f, [(31.6, 7.0), (38.8, 7.2), (39.2, 13.8), (31.8, 14.0)], "earth", seed=12
    )
    grounds.lay_ground(
        p, f, [(4.5, 10.0), (18.0, 10.0), (18.0, 14.0), (4.5, 14.0)], "earth", seed=13, fray=0.6
    )
    _paper_stack(p, f, 19.5, 11.0, 22.0, 0.9, 0.65, 1.0)
    for uu in (8.6, 13.8):
        _paper_digester(p, f, uu, 13.0, 1.7, 10.0)
    _paper_walkway(p, f, (6.2, 16.4), (10.4, 11.3), 10.6)
    _paper_pulp_house(p, f, (-6.0, 0.0, 1.6, 8.0), rng)
    _paper_mill_block(
        p, f, BIG_MILL, MILL_STONE, MILL_EAVES + 0.2, 4.2, rng, 7, (1, 4, 5), [(12.5, 1.1, 2.3)]
    )
    _paper_lucam(p, f, u1, (v0 + v1) / 2, MILL_EAVES, MILL_EAVES + 1.9, 7.2)
    _paper_machine_hall(p, f, BIG_HALL, 6.6, 3.6, rng, (2.0, 5.5, 9.0))
    _paper_race(p, f, (-4.0, 19.6), (-3.2, -0.4), RACE_Z, rng, [5.0], (-1.95, -0.6), 1.45, 2.6)
    _paper_footbridge(p, f, 12.5, (-3.65, -0.4))
    _paper_heap(p, f, (35.5, 10.5), (3.2, 3.0), 3.4, PAPER_CHIPS, rng, 280)
    _paper_barrow(p, f, 35.8, 6.4)
    _paper_person(p, f, 37.8, 7.8, (176, 164, 140), shovel=True)
    for k, (uu, vv) in enumerate(
        ((22.0, -2.4), (23.0, -2.0), (22.6, -3.2), (29.6, -2.4), (30.2, -3.3))
    ):
        _paper_reel(p, f, (uu, vv, 0), 0.55, 1.7, "z", 1.0 - 0.03 * (k % 3))
    _paper_reel(p, f, (25.0, -3.3, 0), 0.55, 1.8, "u")

    def load(p: Painter, f: Frame) -> None:
        _paper_reel(p, f, (32.9, 4.8, 1.12), 0.55, 1.7, "v")
        _paper_reel(p, f, (31.7, 4.8, 1.12), 0.55, 1.7, "v", 0.97)

    _paper_dray(p, f, 32.3, 6.0, load, (146, 88, 52))
    _paper_person(p, f, 31.6, -1.8, (226, 222, 210))
    _paper_person(p, f, 24.4, -3.2, (70, 84, 110), carry=True)
    _paper_person(p, f, 12.3, -2.0, (150, 70, 52), cap=(50, 48, 46), z=0.22)
    return p.sprite()


# The great paper works.


def _paper_conveyor(
    p: Painter, f: Frame, u: float, foot: tuple[float, float], head: tuple[float, float]
) -> None:
    """The chip conveyor: a boarded gallery 1.6 m wide climbing back along v at `u` from `foot`
    (v, z) to `head` (v, z) on iron trestles, its roof of slate, little windows down its side and
    a line of chips spilt under its foot."""
    (v0, z0), (v1, z1) = foot, head
    half, high = 0.8, 1.8

    def at(t: float) -> tuple[float, float]:
        return v0 + (v1 - v0) * t, z0 + (z1 - z0) * t

    for t in np.linspace(0.18, 0.9, 4):
        vv, zz = at(t)
        for du in (-half + 0.1, half - 0.1):
            _rod3(p, f, (u + du, vv, 0), (u + du, vv, zz), 0.2, PAPER_IRON)
        for k in range(1, max(2, int(zz / 2.2))):
            z_a, z_b = zz * (k - 1) / int(zz / 2.2), zz * k / int(zz / 2.2)
            _rod3(p, f, (u + half - 0.1, vv, z_a), (u - half + 0.1, vv, z_b), 0.07, PAPER_IRON)
            _rod3(p, f, (u + half - 0.1, vv, z_b), (u + half - 0.1, vv, z_b), 0.1, PAPER_IRON)
    side = [
        (u + half, v0, z0),
        (u + half, v1, z1),
        (u + half, v1, z1 + high),
        (u + half, v0, z0 + high),
    ]
    _face(p, f, side, PAPER_TAR, 0.8)
    for k in range(1, 40):
        t = k / 40
        vv, zz = at(t)
        _rod3(
            p,
            f,
            (u + half + 0.02, vv, zz + 0.05),
            (u + half + 0.02, vv, zz + high - 0.05),
            0.03,
            shade(PAPER_TAR, 1.5),
        )
    for t in np.linspace(0.12, 0.92, 6):
        vv, zz = at(t)
        win = [
            (u + half + 0.03, vv - 0.35, zz + 0.8),
            (u + half + 0.03, vv + 0.35, zz + 0.8),
            (u + half + 0.03, vv + 0.35, zz + 1.4),
            (u + half + 0.03, vv - 0.35, zz + 1.4),
        ]
        p.polygon([f.at(*q) for q in win], PAPER_GLASS)
    roof = [
        (u - half - 0.2, v0, z0 + high),
        (u + half + 0.2, v0, z0 + high),
        (u + half + 0.2, v1, z1 + high),
        (u - half - 0.2, v1, z1 + high),
    ]
    _face(p, f, roof, PAPER_SLATE, 0.7)
    end = [
        (u - half, v0, z0),
        (u + half, v0, z0),
        (u + half, v0, z0 + high),
        (u - half, v0, z0 + high),
    ]
    _face(p, f, end, shade(PAPER_TAR, 1.2), 0.7)
    p.polygon(
        [
            f.at(u - 0.5, v0 - 0.02, z0 + 0.1),
            f.at(u + 0.5, v0 - 0.02, z0 + 0.1),
            f.at(u + 0.5, v0 - 0.02, z0 + 1.1),
            f.at(u - 0.5, v0 - 0.02, z0 + 1.1),
        ],
        (30, 28, 28),
    )


def _paper_feed_loft(
    p: Painter,
    f: Frame,
    u: tuple[float, float],
    v: tuple[float, float],
    z: float,
    rng: random.Random,
    under: Callable[[], None] | None = None,
    before: Callable[[], None] | None = None,
) -> None:
    """The boarded feed loft over the digesters' heads `z` up, where the conveyor tips the chips
    into them: tarred boards on iron columns, louvres along its side, a slate roof. What stands
    under it (`under`) is drawn before its walls, what meets its front under the eaves (`before`)
    before its roof."""
    (u0, u1), (v0, v1) = u, v
    high = 2.6
    for uu in (u0 + 0.2, u1 - 0.2):
        _rod3(p, f, (uu, v0 + 0.2, 0), (uu, v0 + 0.2, z), 0.24, PAPER_IRON)
    if under is not None:
        under()
    lit, side = _hall(p, f, (u0, u1, v0, v1), z, z + high, PAPER_TAR, None)
    _paper_louvres(p, lit, 0, u1 - u0, z, z + high, max(2, round((u1 - u0) / 2.2)))
    _paper_louvres(p, side, 0, v1 - v0, z, z + high, 1)
    front, back = _paper_roof(
        p, f, (u0, u1, v0, v1), z + high, 1.4, PAPER_SLATE, rng, "back", verge=0.3
    )
    gable = [
        side.at(0, z + high),
        side.at(v1 - v0, z + high),
        side.at((v1 - v0) / 2, z + high + 1.4),
    ]
    p.polygon(gable, side.tone(PAPER_TAR))
    if before is not None:
        before()
    _paper_verge(p, f, front, back, PAPER_SLATE, PAPER_FRAME)
    _roof_plane(p, f, front, PAPER_SLATE, "slate", rng)
    _caps(p, f, front, shade(PAPER_SLATE, 0.9))


def _paper_reel_pyramid(
    p: Painter, f: Frame, u: float, v: float, rows: int, r: float = 0.5, long: float = 1.6
) -> None:
    """Reels of paper lying along v in a pyramid `rows` deep from (u, v), the eye seeing their
    ends."""
    for row in range(rows):
        for k in reversed(range(rows - row)):
            uu = u + k * 2 * r + row * r
            _paper_reel(p, f, (uu, v, row * r * 1.72), r, long, "v", 1.0 - 0.02 * ((k + row) % 3))


# The whole cell of the great paper works, in painter units from its middle: the hexagon's half
# width and the height of its upper corner over its middle.
PAPER_HEX_HALF = 32.6
PAPER_HEX_TOP = 19.57 * PAPER_HEX_HALF / 33.9
PAPER_DUCK: RGB = (236, 232, 222)


def _paper_hex(inset: float = 0.0) -> list[tuple[float, float]]:
    """The corners of the cell's hexagon on the ground, `inset` metres in from its edges, in
    metres (u, v) from its middle: back, right top, right bottom, front, left bottom, left top."""
    half = PAPER_HEX_HALF - inset * M * 1.15
    top = PAPER_HEX_TOP - inset * M * 0.66
    corners = [
        (0, -top),
        (half, -top / 2),
        (half, top / 2),
        (0, top),
        (-half, top / 2),
        (-half, -top / 2),
    ]
    out = []
    for x, y in corners:
        a, b = x / M, 2 * y / M
        out.append(((a + b) / 2, (a - b) / 2))
    return along_hex(out)


def _paper_willow(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """A weeping willow 8 m tall by the pond: a leaning grey trunk, its boughs hidden under a dome
    of leaves that hangs to the ground in long pale fronds."""
    _rod3(p, f, (u, v, 0), (u + 0.3, v, 3.2), 0.6, (110, 98, 84))
    _rod3(p, f, (u + 0.3, v, 3.0), (u - 0.8, v, 5.2), 0.35, (110, 98, 84))
    _rod3(p, f, (u + 0.3, v, 3.0), (u + 1.3, v, 5.4), 0.32, (110, 98, 84))
    greens = ((96, 128, 60), (126, 156, 72), (158, 184, 96), (72, 102, 52))
    x0, y0 = f.at(u + 0.2, v, 5.6)
    r = 3.6 * M
    for _ in range(90):
        t = rng.uniform(-1.0, 1.0)
        top_x = x0 + t * r
        top_y = y0 - r * 0.55 * math.sqrt(max(0.0, 1 - t * t)) + rng.uniform(0, 0.6) * M
        drop = rng.uniform(3.4, 5.6) * M * (1 - 0.3 * abs(t))
        tone = greens[3] if t > 0.35 and rng.random() < 0.6 else rng.choice(greens[:3])
        _bar(
            p,
            (top_x, top_y),
            (top_x + t * 0.4 * M, top_y + drop),
            rng.uniform(0.18, 0.32) * M,
            tone,
        )
    for _ in range(26):
        t = rng.uniform(-0.8, 0.5)
        cx = x0 + t * r
        cy = y0 - r * 0.45 * math.sqrt(max(0.0, 1 - t * t)) + rng.uniform(0, 1.0) * M
        s = rng.uniform(0.5, 0.9) * M
        p.blob(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7, rng.choice(greens[1:3]))


def _paper_duck(p: Painter, f: Frame, u: float, v: float, z: float, facing: int) -> None:
    """A white duck afloat at (u, v), drawn twice its size so it shows, its wake behind it."""
    x, y = f.at(u, v, z)
    m = 2 * M
    p.glaze(
        [
            (x - facing * 0.2 * m, y + 0.04 * m),
            (x - facing * 0.9 * m, y - 0.05 * m),
            (x - facing * 0.9 * m, y + 0.18 * m),
        ],
        PAPER_SKY,
        0.5,
    )
    p.blob(x - 0.24 * m, y - 0.2 * m, x + 0.24 * m, y + 0.04 * m, PAPER_DUCK)
    p.blob(x - 0.18 * m, y - 0.16 * m, x + 0.12 * m, y - 0.04 * m, shade(PAPER_DUCK, 0.86))
    hx = x + facing * 0.2 * m
    p.blob(hx - 0.09 * m, y - 0.38 * m, hx + 0.09 * m, y - 0.2 * m, PAPER_DUCK)
    p.polygon(
        [
            (hx + facing * 0.07 * m, y - 0.31 * m),
            (hx + facing * 0.2 * m, y - 0.28 * m),
            (hx + facing * 0.07 * m, y - 0.25 * m),
        ],
        (232, 150, 52),
    )


def _paper_pond(
    p: Painter,
    f: Frame,
    centre: tuple[float, float],
    radius: tuple[float, float],
    rng: random.Random,
) -> None:
    """The mill pond, its water 0.4 m down inside a bank of trodden earth with a few stones in it:
    the far bank's face showing over the water, the water darkening under it and catching the sky
    nearer the eye, ripples, lily pads, reeds round its edge and ducks swimming."""
    cu, cv = centre
    ru, rv = radius
    z = -0.4
    turns = np.linspace(0, 2 * math.pi, 41)[:-1]
    wobble = [1 + 0.08 * math.sin(3 * t + 1.1) + 0.05 * math.sin(5 * t + 0.4) for t in turns]
    rim = [
        (cu + ru * w * math.cos(t), cv + rv * w * math.sin(t))
        for t, w in zip(turns, wobble, strict=True)
    ]
    window = [f.at(u, v) for u, v in rim]
    water = [f.at(u, v, z) for u, v in rim]
    with _seen_through(p, window):
        p.polygon(window, (104, 86, 62))
        for u, v in rim:
            if v > cv:
                x, y = f.at(u, v)
                r = rng.uniform(0.12, 0.24) * M
                p.blob(
                    x - r,
                    y - r * 0.5,
                    x + r,
                    y + r * 0.5 + 0.3 * M,
                    shade(PAPER_STONE, rng.uniform(0.7, 0.9)),
                )
        with _seen_through(p, water):
            ys = [y for _, y in water]
            top, bottom = min(ys), max(ys)
            xs = [x for x, _ in water]
            left, right = min(xs) - 1, max(xs) + 1
            bands = 12
            for k in range(bands):
                t = k / bands
                deep, mid, sky = np.array(PAPER_DEEP), np.array(PAPER_WATER), np.array(PAPER_SKY)
                colour = deep + (mid - deep) * min(1.0, t * 1.6)
                colour = colour + (sky - colour) * max(0.0, t - 0.45) * 0.8
                a = top + (bottom - top) * t
                b = top + (bottom - top) * (k + 1) / bands + 0.1
                p.polygon(
                    [(left, a), (right, a), (right, b), (left, b)], tuple(int(c) for c in colour)
                )
            for _ in range(30):
                uu = cu + rng.uniform(-0.8, 0.8) * ru
                vv = cv + rng.uniform(-0.8, 0.6) * rv
                long = rng.uniform(0.8, 2.4)
                p.glaze(
                    [
                        f.at(uu, vv, z),
                        f.at(uu + long, vv - long * 0.2, z),
                        f.at(uu + long, vv - long * 0.2 + 0.06, z),
                        f.at(uu, vv + 0.08, z),
                    ],
                    PAPER_SKY,
                    rng.uniform(0.3, 0.6),
                )
            for _ in range(9):
                uu = cu + rng.uniform(-0.75, 0.75) * ru
                vv = cv + rng.uniform(-0.7, 0.7) * rv
                if ((uu - cu) / ru) ** 2 + ((vv - cv) / rv) ** 2 > 0.6:
                    x, y = f.at(uu, vv, z)
                    s = rng.uniform(0.3, 0.45) * M
                    p.blob(x - s, y - s * 0.5, x + s, y + s * 0.5, (70, 112, 58))
                    p.polygon([(x, y), (x + s, y - s * 0.2), (x + s, y + s * 0.2)], (60, 88, 72))
                    if rng.random() < 0.4:
                        p.blob(
                            x - s * 0.3, y - s * 0.45, x + s * 0.2, y - s * 0.05, (240, 226, 232)
                        )
    for k, (u, v) in enumerate(rim):
        if k % 2 or rng.random() < 0.35:
            continue
        x, y = f.at(u, v)
        for _ in range(rng.randint(3, 6)):
            dx = rng.uniform(-0.3, 0.3) * M
            tall = rng.uniform(0.8, 1.6) * M
            tone = rng.choice(((88, 118, 56), (120, 140, 70), (140, 128, 76)))
            _bar(p, (x + dx, y), (x + dx + rng.uniform(-0.15, 0.15) * M, y - tall), 0.08 * M, tone)
        if rng.random() < 0.4:
            _bar(p, (x, y - 0.9 * M), (x, y - 1.25 * M), 0.12 * M, (110, 74, 48))
    _paper_duck(p, f, cu - ru * 0.2, cv + rv * 0.1, z, 1)
    _paper_duck(p, f, cu + ru * 0.25, cv - rv * 0.3, z, -1)
    _paper_duck(p, f, cu + ru * 0.05, cv - rv * 0.05, z, 1)


MEGA_MILL = (-13.0, 3.0, -7.0, 3.0)
MEGA_RACE_V = (-10.4, -7.4)
MEGA_HALL_A = (7.0, 16.0, -9.0, 17.0)
MEGA_HALL_B = (17.5, 26.5, -9.0, 13.0)


def mega_paper_mill() -> Sprite:
    """A great paper works filling its cell: a heap of pale
    wood chips with a boarded conveyor climbing from it to the louvred feed loft over a row of four
    tall riveted digesters; the old stone mill grown two tiers of white louvres for drying, its
    wheel still turning in the race fed from the mill pond, where a weeping willow leans over the
    water, lilies float and ducks swim; two long machine halls under louvred lanterns venting
    steam; a tall buff brick stack of its own smoking behind; and before the halls a yard of reels
    standing in rows and piled in pyramids, drays loading and the drive running down to the gate."""
    rng = random.Random(1897)
    p, f = _paper_canvas(76, 104, (38, 66), (0.0, 0.0))
    _, _, _, front, left_bottom, _ = _paper_hex(3.3)
    u0, u1, v0, v1 = MEGA_MILL

    def on(a: tuple[float, float], b: tuple[float, float], t: float) -> tuple[float, float]:
        return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t

    gate_a, gate_b = on(front, left_bottom, 0.24), on(front, left_bottom, 0.38)
    grounds.lay_ground(
        p,
        f,
        [
            (4.5, -9.6),
            (26.4, -9.6),
            (23.4, -18.4),
            gate_a,
            gate_b,
            (3.5, -20.0),
            (3.5, -4.0),
            (6.5, -4.0),
        ],
        "setts",
        seed=21,
    )
    grounds.lay_ground(
        p,
        f,
        [(-30.0, -8.0), (-25.0, -12.0), (-19.5, -11.0), (-19.5, 0.0), (-24.0, 2.5), (-29.0, -1.0)],
        "earth",
        seed=22,
    )
    grounds.lay_ground(
        p,
        f,
        [(-26.0, 10.5), (-6.0, 10.5), (-6.0, 18.5), (-25.5, 18.5)],
        "cinders",
        seed=23,
        fray=0.6,
    )
    _paper_stack(p, f, -1.0, 14.5, 32.0, 1.4, 0.95, 1.3)

    def digesters() -> None:
        for uu in (-22.0, -18.0, -14.0, -10.0):
            _paper_digester(p, f, uu, 14.6, 1.7, 7.8, 2.4, goose=False)
        _paper_walkway(p, f, (-25.0, -6.5), (11.7, 12.6), 5.8)

    def conveyor() -> None:
        _paper_conveyor(p, f, -24.2, (-1.6, 1.0), (12.6, 10.9))

    _paper_feed_loft(p, f, (-25.0, -6.5), (12.6, 16.6), 10.8, rng, digesters, conveyor)
    _paper_heap(p, f, (-24.6, -5.8), (4.4, 4.2), 4.2, PAPER_CHIPS, rng, 420)
    _paper_barrow(p, f, -19.4, -10.2)
    _paper_person(p, f, -21.0, -9.6, (176, 164, 140), shovel=True)
    _paper_willow(p, f, -16.4, -15.0, rng)
    _paper_pond(p, f, (-10.5, -18.5), (5.4, 3.4), rng)
    _paper_mill_block(
        p,
        f,
        MEGA_MILL,
        MILL_STONE,
        MILL_EAVES + 3.0,
        4.2,
        rng,
        6,
        (1, 4),
        [(11.0, 1.1, 2.3)],
        tiers=2,
    )
    _paper_lucam(p, f, u1, (v0 + v1) / 2, MILL_EAVES + 2.8, MILL_EAVES + 4.7, 9.6)
    _paper_machine_hall(p, f, MEGA_HALL_A, 6.8, 3.6, rng, (4.0, 11.0, 18.0, 23.0))
    _paper_machine_hall(p, f, MEGA_HALL_B, 7.4, 3.8, rng, (5.0, 11.5, 17.0))
    _paper_race(
        p,
        f,
        (u0 - 3.0, u1 + 1.8),
        MEGA_RACE_V,
        RACE_Z,
        rng,
        [u0 + WHEEL_U],
        (-8.75, -7.6),
        WHEEL_Z,
        WHEEL_R,
    )
    _paper_footbridge(p, f, u0 + 11.0, (MEGA_RACE_V[0] - 0.45, MEGA_RACE_V[1]))
    for row, vv in enumerate((-11.4, -12.8, -14.2)):
        for k in range(6):
            _paper_reel(
                p,
                f,
                (18.6 + k * 1.2 + row * 0.6, vv, 0),
                0.5,
                1.6,
                "z",
                1.0 - 0.03 * ((k + row) % 3),
            )
    _paper_reel_pyramid(p, f, 7.2, -14.0, 3)
    _paper_reel_pyramid(p, f, 19.0, -18.4, 2)

    def load_a(p: Painter, f: Frame) -> None:
        _paper_reel(p, f, (12.6, -12.2, 1.12), 0.5, 1.6, "v")
        _paper_reel(p, f, (11.5, -12.2, 1.12), 0.5, 1.6, "v", 0.97)
        _paper_reel(p, f, (12.05, -12.2, 1.98), 0.5, 1.6, "v", 0.99)

    _paper_dray(p, f, 12.0, -11.0, load_a, (146, 88, 52))

    def load_b(p: Painter, f: Frame) -> None:
        _paper_ream_stack(p, f, 4.1, -4.4, 1.12, 2, 2, 2)

    _paper_dray(p, f, 5.0, -3.0, load_b, (96, 70, 52))
    _paper_person(p, f, 10.0, -11.6, (226, 222, 210))
    _paper_person(p, f, 16.4, -16.0, (70, 84, 110), carry=True)
    _paper_person(p, f, 24.0, -16.6, (150, 70, 52))
    _paper_person(p, f, 4.0, -0.6, (226, 222, 210), carry=True)
    _paper_person(p, f, -4.4, -12.0, (90, 96, 80), cap=(50, 48, 46))
    _paper_person(p, f, -13.0, -14.2, (120, 82, 60))
    return p.sprite()
