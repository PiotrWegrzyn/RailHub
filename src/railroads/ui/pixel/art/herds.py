"""The animal farms, each a holding in the countryside that fills most of its cell, measured in
metres by the house (parts.METRE) and with the animals drawn twice their size (parts.BEAST), the
hens four times, so they show what the farm keeps: a cattle farm's pasture before its red barn, a
pig farm's paddocks rooted to mud round their arks, a poultry farm's free range round its long
henhouse, and a mink ranch's rows of open-sided sheds. The land's own grass runs on under them:
only the ground the stock tread bare or churn to mud where they gather is laid, soft, in the
textures of railroads.ui.pixel.art.grounds, and the fences run round the cell level with the
roads along its edges, with gates, paths running out through them and bushes, rank grass and
trees of the hedgerow along them, like a farm on a model railway's layout."""

import math
import random
from collections.abc import Callable
from itertools import pairwise

from PIL import Image, ImageChops

from railroads.ui.pixel.art.farms import _floored, _laid
from railroads.ui.pixel.art.furs_and_cocoa import (
    CAST,
    NEST,
    _cast,
    _disc,
    _feed_cart,
    _feed_house,
    _gable_roof,
    _mink,
    _mink_shed,
    _oval_glaze,
    _ranch_house,
)
from railroads.ui.pixel.art.homes import (
    SHADED,
    Face,
    Frame,
    Roof,
    Slope,
    Wall,
    _arc,
    _band,
    _caps,
    _casement,
    _door,
    _hall,
    _pane,
    _rod,
    _roof_plane,
    _strip,
    _verge_shadow,
)
from railroads.ui.pixel.art.painter import RGB, Painter, Point, Sprite, drawn_at, fineness, shade
from railroads.ui.pixel.art.parts import BEAST, METRE, SCALE, _bar, _turned, _vault

M = METRE

type Ground = tuple[float, float, float, float]
type Profile = list[tuple[float, float]]

# What the stock tread the ground to: the land shows through it.
TRODDEN: RGB = (146, 122, 86)
MUD: RGB = (104, 80, 56)
WET_MUD: RGB = (78, 62, 48)
STRAW: RGB = (222, 192, 118)
HAY: RGB = (214, 182, 104)
WATER: RGB = (100, 134, 150)
CONCRETE: RGB = (180, 176, 166)
GALVANISED: RGB = (184, 188, 190)
POST: RGB = (122, 104, 82)

# The models are painted matt and weathered gently, in warm earthy colours.
BARN_RED: RGB = (158, 72, 56)
BARN_TRIM: RGB = (234, 228, 214)
BARN_ROOF: RGB = (96, 94, 98)
SILO: RGB = (204, 198, 186)
SILO_DOME: RGB = (150, 156, 158)
DUTCH_ROOF: RGB = (100, 118, 100)
STEEL: RGB = (88, 92, 94)


def _holding(long: float, deep: float) -> Frame:
    """The frame of a holding `long` along its lit side and `deep` back, its middle on the
    anchor."""
    return Frame(*Frame(0, 0).at(-long / 2, -deep / 2))


def _round(f: Frame, u: float, v: float, r: float, squash: float = 1.0) -> tuple[float, ...]:
    """The screen ellipse (left, top, right, bottom) of a round patch `r` metres across the
    ground at (u, v), `squash` as long across as it is wide."""
    x, y = f.at(u, v)
    w = r * math.sqrt(2) * M
    return x - w, y - w / 2 * squash, x + w, y + w / 2 * squash


def _fleck(p: Painter, x: float, y: float, colour: RGB, r: float = 0.09) -> None:
    """A speck of something `r` metres across lying at (x, y), such as a wisp of straw."""
    p.blob(x - r * M, y - r * 0.6 * M, x + r * M, y + r * 0.6 * M, colour)


def _runs(long: float, gaps: tuple[tuple[float, float], ...]) -> list[tuple[float, float]]:
    """The stretches of a fence `long` metres long left between its `gaps`."""
    runs, start = [], 0.0
    for a, b in sorted(gaps):
        runs.append((start, a))
        start = b
    runs.append((start, long))
    return [(a, b) for a, b in runs if b - a > 0.2]


# The land round and under a holding --------------------------------------------------------------

# How far a holding's fence runs from the middle of its cell, in painter units: round the cell's
# hexagon set in from its edges, level with the roads along them and clear of their verges
# (railroads.ui.pixel.art.fences).
HERD_HEX = 29.0

type Spot = tuple[float, float]
type Round = tuple[float, float, float]


def _herd_hex(middle: Spot, half: float = HERD_HEX) -> list[Spot]:
    """The corners on the ground (u, v) of the cell's hexagon drawn `half` painter units either
    side of the ground point `middle`: front, right front, right back, back, left back and left
    front, so that each stretch between two of them runs along one of the cell's edges."""
    top = half * math.tan(math.pi / 6)
    corners = (
        (0, top),
        (half, top / 2),
        (half, -top / 2),
        (0, -top),
        (-half, -top / 2),
        (-half, top / 2),
    )
    return [
        (middle[0] + (x + 2 * y) / (2 * M), middle[1] + (x - 2 * y) / (2 * M)) for x, y in corners
    ]


def _herd_meet(at: Spot, toward: Spot, outline: list[Spot]) -> Spot:
    """Where a line on the ground from `at`, inside the closed `outline`, heading towards
    `toward` runs into it."""
    du, dv = toward[0] - at[0], toward[1] - at[1]
    reach = math.inf
    for (u0, v0), (u1, v1) in _segments(outline):
        eu, ev = u1 - u0, v1 - v0
        det = ev * -du + eu * dv
        if abs(det) < 1e-9:
            continue
        ru, rv = u0 - at[0], v0 - at[1]
        s, t = (eu * rv - ev * ru) / det, (du * rv - dv * ru) / det
        if s > 1e-6 and -1e-6 <= t <= 1 + 1e-6:
            reach = min(reach, s)
    return at[0] + du * reach, at[1] + dv * reach


def _herd_inward(a: Spot, b: Spot, inside: Spot) -> Spot:
    """The unit step on the ground across the stretch from `a` to `b` towards `inside`."""
    long = math.hypot(b[0] - a[0], b[1] - a[1])
    nu, nv = -(b[1] - a[1]) / long, (b[0] - a[0]) / long
    mu, mv = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    if (inside[0] - mu) * nu + (inside[1] - mv) * nv < 0:
        return -nu, -nv
    return nu, nv


def _herd_rough(spots: list[Round], rng: random.Random, lumps: int = 7) -> list[Round]:
    """The rounds (u, v, r) of a ragged patch about each of `spots` (u, v, r): a core and `lumps`
    lumps round it."""
    rounds = []
    for u, v, r in spots:
        rounds.append((u, v, r * 0.55))
        for _ in range(lumps):
            a, d = rng.uniform(0, 2 * math.pi), rng.uniform(0.15, 0.75) * r
            rounds.append((u + d * math.cos(a), v + d * math.sin(a), r * rng.uniform(0.25, 0.55)))
    return rounds


def _herd_track(
    points: list[Spot], wide: float, rng: random.Random, fade: float = 0.0
) -> list[Round]:
    """The rounds (u, v, r) of a path `wide` metres across through the ground points `points`,
    wavering a little and narrowing away over its last `fade` metres."""
    spots: list[Spot] = []
    for (u0, v0), (u1, v1) in pairwise(points):
        steps = max(1, round(math.hypot(u1 - u0, v1 - v0) / (wide * 0.45)))
        spots += [(u0 + (u1 - u0) * k / steps, v0 + (v1 - v0) * k / steps) for k in range(steps)]
    spots.append(points[-1])
    total = sum(math.hypot(u1 - u0, v1 - v0) for (u0, v0), (u1, v1) in pairwise(points))
    walked, last, rounds = 0.0, spots[0], []
    for u, v in spots:
        walked += math.hypot(u - last[0], v - last[1])
        last = (u, v)
        left = total - walked
        thin = 1.0 if fade <= 0 or left > fade else 0.35 + 0.65 * left / fade
        r = wide / 2 * rng.uniform(0.8, 1.1) * thin
        jitter = 0.15 * wide
        rounds.append((u + rng.uniform(-jitter, jitter), v + rng.uniform(-jitter, jitter), r))
    return rounds


def _herd_lay(
    p: Painter,
    f: Frame,
    rounds: list[Round],
    surface: str,
    seed: int,
    strength: float = 1.0,
    blur: float = 0.5,
) -> None:
    """`surface` (railroads.ui.pixel.art.grounds) laid soft over the ground rounds (u, v, r), the
    ground the stock tread bare or churn to mud (farms._laid)."""
    _laid(p, [_round(f, u, v, r) for u, v, r in rounds], surface, strength, blur, seed)


FLOCK: tuple[RGB, ...] = ((40, 64, 34), (56, 86, 42), (76, 108, 52), (102, 134, 66), (128, 156, 80))
RANK: tuple[RGB, ...] = ((62, 92, 42), (84, 118, 54), (118, 146, 70), (150, 164, 88))
FENCE_WHITE: RGB = (226, 222, 206)
MOSS: RGB = (106, 120, 70)


def _tussock(
    p: Painter, x: float, y: float, r: float, rng: random.Random, flower: RGB | None = None
) -> None:
    """A clump of rank grass the stock leave standing, its blades dark at the foot and pale at
    their tips, with a thistle's or a buttercup's flower in it now and then."""
    m = M
    for _ in range(9):
        dx, dy = rng.uniform(-1, 1) * r, rng.uniform(-0.6, 0.2) * r
        tone = RANK[0] if dy > -0.1 * r else rng.choice(RANK[1:])
        rr = rng.uniform(0.1, 0.18) * m
        p.blob(x + dx * m - rr, y + dy * m - rr * 1.6, x + dx * m + rr, y + dy * m + rr * 0.4, tone)
    if flower is not None:
        fx, fy = x + rng.uniform(-0.5, 0.5) * r * m, y - r * 0.9 * m
        p.blob(fx - 0.1 * m, fy - 0.1 * m, fx + 0.1 * m, fy + 0.08 * m, flower)


def _bush(
    p: Painter, x: float, y: float, r: float, rng: random.Random, blossom: RGB | None = None
) -> None:
    """A bush of the hedgerow `r` metres round, like a clump of model flock: a dark mound
    speckled over with lighter greens, lit on its upper left, its rim fuzzy, a soft shadow under
    it."""
    m = M
    w, h = r * 1.3 * m, r * 1.05 * m
    _oval_glaze(p, x - w * 0.8, y - h * 0.3, x + w * 1.5, y + h * 0.45, CAST, 0.3)
    for k in range(4):
        dx, dy = rng.uniform(-0.45, 0.45) * w, rng.uniform(-0.25, 0.1) * h
        p.blob(
            x + dx - w * 0.6,
            y + dy - h * 1.5,
            x + dx + w * 0.6,
            y + dy + 0.1 * h,
            FLOCK[0] if k else shade(FLOCK[0], 0.9),
        )
    for _ in range(int(26 * r * r) + 14):
        a = rng.uniform(0, 2 * math.pi)
        d = rng.uniform(0, 1) ** 0.6
        dx, dy = math.cos(a) * d * w * 0.95, -h * 0.75 + math.sin(a) * d * h * 0.85
        lit = -(math.cos(a) * 0.7 + math.sin(a) * 0.7) * d
        pick = 1 + max(0, min(3, round(1.4 + 1.6 * lit + rng.uniform(-0.7, 0.7))))
        rr = rng.uniform(0.09, 0.17) * m
        p.blob(x + dx - rr, y + dy - rr, x + dx + rr, y + dy + rr, FLOCK[pick])
    if blossom is not None:
        for _ in range(int(5 * r)):
            a, d = rng.uniform(0, 2 * math.pi), rng.uniform(0.2, 0.9)
            bx, by = x + math.cos(a) * d * w * 0.8, y - h * 0.8 + math.sin(a) * d * h * 0.6
            p.blob(bx - 0.07 * m, by - 0.07 * m, bx + 0.07 * m, by + 0.07 * m, blossom)


def _tree(p: Painter, x: float, y: float, look: int) -> None:
    """One of the leafy trees of the map's woods standing on (x, y), as the map draws it alone."""
    from railroads.ui.pixel.art.nature import woods_tree

    k = fineness()
    with drawn_at(k / SCALE):
        tree = woods_tree("leafy", look)
    dx = round(p.anchor[0] + x * k) - tree.anchor[0]
    dy = round(p.anchor[1] + y * k) - tree.anchor[1]
    image = tree.image
    if dx < 0 or dy < 0:
        image = image.crop((max(0, -dx), max(0, -dy), image.width, image.height))
        dx, dy = max(0, dx), max(0, dy)
    p.image.alpha_composite(image, (dx, dy))


def _hedgerow(
    p: Painter,
    f: Frame,
    a: tuple[float, float],
    b: tuple[float, float],
    out: float,
    rng: random.Random,
    gaps: tuple[tuple[float, float], ...] = (),
    every: float = 2.6,
    blossom: RGB | None = None,
) -> None:
    """Bushes and rank grass along the ground from `a` to `b` (u, v), `out` metres to its left
    looking from `a` to `b`, with gaps here and there and at `gaps` (from, to along it)."""
    (u0, v0), (u1, v1) = a, b
    long = math.hypot(u1 - u0, v1 - v0)
    nu, nv = -(v1 - v0) / long, (u1 - u0) / long
    items: list[tuple[float, float, float, str]] = []
    t = rng.uniform(0.3, 1.5)
    while t < long - 0.5:
        if not any(g0 - 1.0 < t < g1 + 1.0 for g0, g1 in gaps):
            o = out + rng.uniform(-0.5, 0.6)
            u, v = u0 + (u1 - u0) * t / long + nu * o, v0 + (v1 - v0) * t / long + nv * o
            if rng.random() < 0.72:
                items.append((u, v, rng.uniform(0.9, 1.7), "bush"))
            else:
                items.append((u, v, rng.uniform(0.6, 1.0), "tuft"))
        t += every * rng.uniform(0.6, 1.3)
    for u, v, r, kind in sorted(items, key=lambda i: i[0] - i[1]):
        x, y = f.at(u, v)
        if kind == "bush":
            _bush(p, x, y, r, rng, blossom if rng.random() < 0.4 else None)
        else:
            _tussock(p, x, y, r, rng)


def _white_rails(
    p: Painter,
    f: Frame,
    start: tuple[float, float],
    end: tuple[float, float],
    rng: random.Random,
    gaps: tuple[tuple[float, float], ...] = (),
    rails: tuple[float, ...] = (0.45, 0.85, 1.2),
) -> None:
    """A post-and-rail fence painted white from `start` to `end` (u, v): square posts 1.3 m tall
    about every 2.4 m, none quite upright nor evenly spaced, rails sagging a touch between them,
    the paint weathered grey and green with moss low down."""
    (u0, v0), (u1, v1) = start, end
    long = math.hypot(u1 - u0, v1 - v0)
    tone = 1.0 if abs(u1 - u0) >= abs(v1 - v0) else SHADED

    def at(t: float, z: float) -> Point:
        return f.at(u0 + (u1 - u0) * t / long, v0 + (v1 - v0) * t / long, z)

    for a, b in _runs(long, gaps):
        count = max(1, round((b - a) / 2.4))
        posts = (
            [a]
            + [a + (b - a) * (k + rng.uniform(-0.12, 0.12)) / count for k in range(1, count)]
            + [b]
        )
        leans = [rng.uniform(-0.06, 0.06) for _ in posts]
        for z in rails:
            for t0, t1 in pairwise(posts):
                sag = rng.uniform(0.0, 0.05)
                mid = (t0 + t1) / 2
                for s0, s1, z0, z1 in ((t0, mid, z, z - sag), (mid, t1, z - sag, z)):
                    _bar(
                        p,
                        at(s0, z0 - 0.05),
                        at(s1, z1 - 0.05),
                        0.05 * M,
                        shade(FENCE_WHITE, 0.62 * tone),
                    )
                    _bar(
                        p,
                        at(s0, z0),
                        at(s1, z1),
                        0.09 * M,
                        shade(FENCE_WHITE, tone * rng.uniform(0.92, 1.0)),
                    )
        for t, lean in zip(posts, leans, strict=True):
            foot, head = at(t, 0), at(t + lean, 1.32)
            _bar(p, foot, head, 0.17 * M, shade(FENCE_WHITE, 0.95 * tone))
            _bar(p, foot, at(t + lean * 0.2, 0.28), 0.17 * M, shade(MOSS, tone))
            _bar(p, at(t + lean * 0.95, 1.24), head, 0.17 * M, shade(FENCE_WHITE, 1.06 * tone))


def _white_gate(
    p: Painter,
    f: Frame,
    hinge: tuple[float, float],
    latch: tuple[float, float],
    swing: float = 0.0,
) -> None:
    """A white five-barred field gate hung on a stout post at `hinge`, shutting against one at
    `latch`, swung `swing` radians open (towards the viewer when positive)."""
    tone = 1.0 if abs(latch[0] - hinge[0]) >= abs(latch[1] - hinge[1]) else SHADED
    for u, v in (hinge, latch):
        _bar(p, f.at(u, v), f.at(u, v, 1.45), 0.24 * M, shade(FENCE_WHITE, 0.92 * tone))
        _bar(p, f.at(u, v), f.at(u, v, 0.3), 0.24 * M, shade(MOSS, tone))
    du, dv = latch[0] - hinge[0], latch[1] - hinge[1]
    c, s = math.cos(swing), math.sin(swing)
    eu, ev = hinge[0] + du * c + dv * s, hinge[1] - du * s + dv * c

    def at(t: float, z: float) -> Point:
        return f.at(hinge[0] + (eu - hinge[0]) * t, hinge[1] + (ev - hinge[1]) * t, z)

    lit = shade(FENCE_WHITE, tone)
    for z in (0.3, 0.55, 0.8, 1.05, 1.3):
        _bar(p, at(0.05, z - 0.04), at(0.97, z - 0.04), 0.05 * M, shade(FENCE_WHITE, 0.62 * tone))
        _bar(p, at(0.05, z), at(0.97, z), 0.08 * M, lit)
    for t in (0.05, 0.97):
        _bar(p, at(t, 0.25), at(t, 1.35), 0.11 * M, lit)
    _bar(p, at(0.07, 0.3), at(0.6, 1.3), 0.08 * M, lit)


def _picket(
    p: Painter,
    f: Frame,
    start: tuple[float, float],
    end: tuple[float, float],
    gaps: tuple[tuple[float, float], ...] = (),
) -> None:
    """A white picket fence a metre high from `start` to `end` (u, v), open at `gaps`."""
    (u0, v0), (u1, v1) = start, end
    long = math.hypot(u1 - u0, v1 - v0)
    tone = 1.0 if abs(u1 - u0) >= abs(v1 - v0) else SHADED

    def at(t: float, z: float) -> Point:
        return f.at(u0 + (u1 - u0) * t / long, v0 + (v1 - v0) * t / long, z)

    for a, b in _runs(long, gaps):
        for z in (0.3, 0.72):
            _bar(p, at(a, z), at(b, z), 0.06 * M, shade(FENCE_WHITE, 0.7 * tone))
        t = a + 0.08
        while t < b - 0.04:
            _bar(p, at(t, 0.0), at(t, 0.9), 0.1 * M, shade(FENCE_WHITE, 0.97 * tone))
            _bar(p, at(t, 0.86), at(t, 0.98), 0.06 * M, shade(FENCE_WHITE, 1.05 * tone))
            t += 0.32
        for t in (a, b):
            _bar(p, at(t, 0), at(t, 1.08), 0.13 * M, shade(FENCE_WHITE, 0.9 * tone))


GREY_LICHEN: tuple[RGB, ...] = ((122, 126, 100), (140, 138, 112), (110, 116, 90))
OCHRE_LICHEN: tuple[RGB, ...] = ((176, 156, 112), (158, 146, 116), (138, 128, 100))


def _moss(
    p: Painter,
    g: Frame,
    roof: Roof,
    rng: random.Random,
    count: int,
    tones: tuple[RGB, ...] = GREY_LICHEN,
) -> None:
    """Lichen grown in soft smudges of `tones` over the roof's near plane, thickest along its
    eaves, weathering it gently."""
    plane = roof.planes[0]
    for _ in range(count):
        a = rng.uniform(0.3, plane.length - 0.3)
        b = plane.reach(a) * rng.uniform(0, 1) ** 2.2
        x, y = g.spot(plane.spot(a, b))
        r = rng.uniform(0.15, 0.32) * M
        _oval_glaze(
            p,
            x - r * 1.6,
            y - r * 0.6,
            x + r * 1.6,
            y + r * 0.6,
            rng.choice(tones),
            rng.uniform(0.14, 0.26),
        )


def _muck_heap(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """A heap of dung and soiled straw mucked out of the stalls, 1.9 m high, dark and wet at its
    foot, straw strewn over its top."""
    x, y = f.at(u, v)
    w = 1.6 * math.sqrt(2) * M
    p.soft([_round(f, u, v, 2.0)], (70, 56, 42), 0.55, 0.4)
    _oval_glaze(p, x - w * 0.6, y - w * 0.3, x + w * 1.6, y + w * 0.55, CAST, 0.3)
    dung = (98, 76, 54)
    _turned(
        p,
        x,
        y,
        [(0, w), (0.6 * M, w * 0.88), (1.2 * M, w * 0.6), (1.7 * M, w * 0.28), (1.9 * M, 0)],
        dung,
    )
    _oval_glaze(p, x - w * 0.55, y - 1.75 * M, x + w * 0.05, y - 0.9 * M, shade(dung, 1.2), 0.7)
    for _ in range(16):
        a, d = rng.uniform(math.pi, 2 * math.pi), rng.uniform(0, 0.55)
        sx, sy = x + w * d * math.cos(a), y - 1.9 * M * (1 - d) + w * 0.25 * d * math.sin(a)
        _fleck(p, sx, sy, shade(STRAW, rng.uniform(0.72, 1.0)), 0.12)


def _streaks(
    p: Painter, face: Face, width: float, high: float, rng: random.Random, colour: RGB, count: int
) -> None:
    """Rain streaks run down a wall from under its eaves, and the splash of the yard's dirt
    along its foot, weathering it gently."""
    a = face.at
    for _ in range(count):
        s, w, drop = rng.uniform(0.3, width - 0.6), rng.uniform(0.15, 0.45), rng.uniform(0.6, 1.8)
        p.glaze(
            [a(s, high), a(s + w, high), a(s + w * 0.7, high - drop), a(s + w * 0.3, high - drop)],
            face.tone(shade(colour, 0.55)),
            0.14,
        )
    p.glaze([a(0, 0), a(width, 0), a(width, 0.45), a(0, 0.45)], face.tone(TRODDEN), 0.2)


# Beasts -----------------------------------------------------------------------------------------

SHADE_TONE: RGB = (24, 22, 34)
LIGHT_TONE: RGB = (255, 250, 236)


def _smooth(points: Profile, rounds: int = 2) -> Profile:
    """A closed outline through `points` with its corners rounded off (Chaikin)."""
    for _ in range(rounds):
        out: Profile = []
        for (x0, z0), (x1, z1) in zip(points, points[1:] + points[:1], strict=True):
            out += [
                (0.75 * x0 + 0.25 * x1, 0.75 * z0 + 0.25 * z1),
                (0.25 * x0 + 0.75 * x1, 0.25 * z0 + 0.75 * z1),
            ]
        points = out
    return points


def _blot(
    cx: float, cz: float, rx: float, rz: float, rng: random.Random, sides: int = 9
) -> Profile:
    """An irregular rounded blotch round (cx, cz), `rx` by `rz` metres."""
    wobble = [rng.uniform(0.6, 1.3) for _ in range(sides)]
    return _smooth(
        [
            (
                cx + rx * wobble[i] * math.cos(2 * math.pi * i / sides),
                cz + rz * wobble[i] * math.sin(2 * math.pi * i / sides),
            )
            for i in range(sides)
        ],
        2,
    )


def _shifted(profile: Profile, dx: float = 0.0, dz: float = 0.0) -> Profile:
    return [(x + dx, z + dz) for x, z in profile]


def _set(profile: Profile, pivot: tuple[float, float], angle: float) -> Profile:
    """`profile`, drawn round (0, 0), set with that point on `pivot` and turned by `angle`."""
    c, s = math.cos(angle), math.sin(angle)
    return [(pivot[0] + a * c - b * s, pivot[1] + a * s + b * c) for a, b in profile]


class Pose:
    """Where a beast stands and which way it heads, mapping its own metres onto the sprite: `x`
    forward along it, `y` across it towards the viewer and `z` up, `metre` units to a metre. Its
    length is drawn a little shorter than the map's ground would have it, so it keeps the build
    of the beast it is."""

    def __init__(self, x: float, y: float, heading: float, metre: float) -> None:
        self.x, self.y, self.metre = x, y, metre
        c, s = math.cos(heading), math.sin(heading)
        e1, e2 = 1.2 * metre, 0.6 * metre
        self.forward = (c * e1, s * e2)
        nx, ny = (-s, c) if c >= 0 else (s, -c)
        self.across = (nx * e1, ny * e2)

    def at(self, x: float, y: float, z: float) -> Point:
        return (
            self.x + x * self.forward[0] + y * self.across[0],
            self.y + x * self.forward[1] + y * self.across[1] - z * self.metre,
        )

    def outline(self, profile: Profile, y: float = 0.0, lift: float = 0.0) -> list[Point]:
        return [(a, b - lift) for a, b in (self.at(px, y, pz) for px, pz in profile)]


def _part(
    p: Painter,
    pose: Pose,
    profile: Profile,
    colour: RGB,
    blots: list[tuple[Profile, RGB]] = (),
    bands: list[tuple[Profile, RGB, float]] = (),
    y: float = 0.0,
    lift: float = 0.0,
) -> None:
    """A part of a beast, its outline `profile` (x, z) `y` across it and raised `lift` units on
    the sprite, in `colour`, with `blots` of other colours and see-through `bands` of shade or
    light over it, all clipped to its outline."""
    xs = pose.outline(profile, y, lift)
    left, right = min(a for a, _ in xs), max(a for a, _ in xs)
    top, bottom = min(b for _, b in xs), max(b for _, b in xs)
    k = fineness()
    q = Painter(right - left + 2, bottom - top + 2, (1 - left, 1 - top))
    q.polygon(xs, colour)
    mask = q.image.getchannel("A").copy()
    for blot, tone in blots:
        q.polygon(pose.outline(blot, y, lift), tone)
    for band, tone, alpha in bands:
        q.glaze(pose.outline(band, y, lift), tone, alpha)
    r, g, b, a = q.image.split()
    image = Image.merge("RGBA", (r, g, b, ImageChops.darker(a, mask)))
    dx, dy = p.anchor[0] - q.anchor[0], p.anchor[1] - q.anchor[1]
    if dx < 0 or dy < 0:
        image = image.crop((max(0, -dx), max(0, -dy), image.width, image.height))
        dx, dy = max(0, dx), max(0, dy)
    p.image.alpha_composite(image, (dx, dy))
    del k


def _contact(
    p: Painter, pose: Pose, back: float, front: float, wide: float, alpha: float = 0.3
) -> None:
    """The soft shadow a beast casts on the ground under it, from `back` to `front` along it and
    `wide` across, falling a little away from the light."""
    pts = [pose.at(x, y, 0) for x in (back, front) for y in (-wide, wide)]
    xs, ys = [a for a, _ in pts], [b for _, b in pts]
    m = pose.metre
    _oval_glaze(
        p,
        min(xs) - 0.05 * m,
        min(ys) - 0.08 * m,
        max(xs) + 0.25 * m,
        max(ys) + 0.12 * m,
        CAST,
        alpha,
    )


# Cattle -----------------------------------------------------------------------------------------


# A coat: its ground colour, its patches' colour and how much of it they cover, its head's colour,
# its legs' colour below the knee, a white blaze down its face, an udder, and horns.
class Coat:
    def __init__(
        self,
        ground: RGB,
        patch: RGB | None = None,
        share: float = 0.0,
        head: RGB | None = None,
        socks: RGB | None = None,
        blaze: bool = False,
        udder: bool = False,
        horns: bool = False,
    ) -> None:
        self.ground, self.patch, self.share = ground, patch, share
        self.head, self.socks, self.blaze = head or ground, socks or ground, blaze
        self.udder, self.horns = udder, horns


PIEBALD_WHITE: RGB = (240, 236, 226)
PIEBALD_BLACK: RGB = (46, 44, 48)
RED_BROWN: RGB = (148, 72, 44)
HOLSTEIN = Coat(PIEBALD_WHITE, PIEBALD_BLACK, 0.5, PIEBALD_BLACK, PIEBALD_WHITE, True, True)
RED_PIED = Coat(PIEBALD_WHITE, RED_BROWN, 0.45, RED_BROWN, PIEBALD_WHITE, True, True)
SIMMENTAL = Coat(
    (196, 128, 70), PIEBALD_WHITE, 0.3, PIEBALD_WHITE, PIEBALD_WHITE, False, True, True
)
HEREFORD = Coat(RED_BROWN, None, 0.0, PIEBALD_WHITE, (232, 226, 214), False, False, True)
ANGUS = Coat((42, 40, 44))
RED_POLL = Coat((156, 70, 44))

COW_BODY: Profile = _smooth(
    [
        (-1.04, 1.3),
        (-0.5, 1.27),
        (0.1, 1.27),
        (0.5, 1.33),
        (0.8, 1.22),
        (0.88, 0.92),
        (0.76, 0.66),
        (0.45, 0.55),
        (-0.05, 0.5),
        (-0.45, 0.53),
        (-0.75, 0.62),
        (-1.0, 0.78),
        (-1.12, 1.0),
        (-1.12, 1.22),
    ],
    3,
)
COW_LYING: Profile = _smooth(
    [
        (-1.04, 0.82),
        (-0.5, 0.86),
        (0.1, 0.86),
        (0.5, 0.92),
        (0.8, 0.8),
        (0.9, 0.45),
        (0.78, 0.12),
        (0.4, 0.02),
        (-0.4, 0.02),
        (-0.92, 0.08),
        (-1.12, 0.34),
        (-1.12, 0.66),
    ],
    3,
)
COW_HEAD: Profile = _smooth(
    [
        (0.0, 0.08),
        (0.18, 0.1),
        (0.42, 0.06),
        (0.58, 0.02),
        (0.62, -0.08),
        (0.57, -0.18),
        (0.38, -0.18),
        (0.16, -0.22),
        (-0.02, -0.18),
        (-0.07, -0.05),
    ],
    2,
)
MUZZLE: Profile = _smooth([(0.45, 0.03), (0.63, 0.0), (0.63, -0.17), (0.45, -0.19)], 1)
BLAZE: Profile = _smooth(
    [(0.06, 0.07), (0.3, 0.07), (0.5, 0.02), (0.5, -0.04), (0.3, -0.02), (0.06, -0.02)], 1
)
FRONT_LEG: Profile = [
    (0.42, 0.72),
    (0.7, 0.72),
    (0.66, 0.36),
    (0.63, 0.07),
    (0.67, 0.0),
    (0.52, 0.0),
    (0.53, 0.07),
    (0.49, 0.36),
]
HIND_LEG: Profile = [
    (-0.58, 0.88),
    (-0.63, 0.56),
    (-0.79, 0.37),
    (-0.82, 0.07),
    (-0.79, 0.0),
    (-0.95, 0.0),
    (-0.95, 0.07),
    (-1.0, 0.38),
    (-1.06, 0.64),
    (-1.03, 0.9),
]
UDDER: Profile = _smooth(
    [(-0.74, 0.56), (-0.36, 0.56), (-0.34, 0.42), (-0.48, 0.34), (-0.7, 0.38)], 2
)


def _hooves(leg: Profile) -> Profile:
    xs = [px for px, pz in leg if pz <= 0.08]
    return [
        (min(xs) - 0.03, 0.08),
        (max(xs) + 0.03, 0.08),
        (max(xs) + 0.03, -0.02),
        (min(xs) - 0.03, -0.02),
    ]


def _patches(
    rng: random.Random, share: float, box: tuple[float, float, float, float]
) -> list[Profile]:
    """Big irregular patches enough to cover about `share` of a coat over the side `box`."""
    x0, x1, z0, z1 = box
    found: list[Profile] = []
    area, target = 0.0, share * (x1 - x0) * (z1 - z0) * 1.15
    while area < target and len(found) < 9:
        rx, rz = rng.uniform(0.2, 0.42), rng.uniform(0.16, 0.3)
        found.append(_blot(rng.uniform(x0, x1), rng.uniform(z0, z1), rx, rz, rng))
        area += math.pi * rx * rz
    return found


def cow(
    p: Painter,
    x: float,
    y: float,
    coat: Coat,
    heading: float,
    pose: str,
    rng: random.Random,
    metre: float = BEAST,
) -> None:
    """A cow standing on (x, y), drawn twice her size (BEAST), 2.4 m long and 1.3 m to her
    withers: a deep barrel of a body on short legs, a square rump and a straight back, her heavy
    head carried low with her ears out sideways, an udder if she is milked, short horns if she
    keeps them, and her coat: bold patches over a white ground, or plain; standing, grazing with
    her muzzle down in the grass, or lying with her legs folded under her."""
    b = Pose(x, y, heading, metre)
    lying = pose == "lie"
    body = COW_LYING if lying else COW_BODY
    low = 0.0 if lying else 0.5
    _contact(p, b, -1.1, 0.95, 0.42, 0.32)
    if coat.patch is not None:
        patches = _patches(
            rng, coat.share, (-1.05, 0.75, low + 0.1, (0.86 if lying else 1.3) - 0.05)
        )
    else:
        patches = []
    back = 0.2 * metre
    if lying:
        poll, angle = (0.98, 1.0), -0.5
    elif pose == "graze":
        poll, angle = (1.02, 0.62), -1.3
    else:
        poll, angle = (0.98, 1.2), -0.62
    head = _set(COW_HEAD, poll, angle)
    throat = head[len(head) * 3 // 4]
    top_z = 0.9 if lying else 1.33
    neck = [
        (0.3, top_z),
        (poll[0] + 0.03, poll[1] + 0.08),
        throat,
        (0.74, (0.4 if lying else 0.66)),
    ]
    if not lying:
        for leg, dx in ((FRONT_LEG, 0.09), (HIND_LEG, 0.07)):
            moved = _shifted(leg, dx)
            _part(p, b, moved, shade(coat.socks, 0.72), [(_hooves(moved), (70, 64, 60))], y=-0.18)
    light = shade(coat.ground, 1.08)
    _part(
        p,
        b,
        body,
        light,
        [(blot, shade(coat.patch, 1.12)) for blot in patches] if coat.patch else [],
        lift=back,
    )
    _part(p, b, neck, light, lift=back * 0.7)
    _ear(p, b, poll, angle, -1, coat.head)
    under = [
        (-1.4, 0.74 if not lying else 0.3),
        (1.2, 0.74 if not lying else 0.3),
        (1.2, -0.3),
        (-1.4, -0.3),
    ]
    belly = [
        (-1.4, 0.6 if not lying else 0.14),
        (1.2, 0.6 if not lying else 0.14),
        (1.2, -0.3),
        (-1.4, -0.3),
    ]
    bands = [(under, SHADE_TONE, 0.16), (belly, SHADE_TONE, 0.2)]
    _part(
        p,
        b,
        body,
        coat.ground,
        [(blot, coat.patch) for blot in patches] if coat.patch else [],
        bands,
    )
    _part(
        p,
        b,
        neck,
        coat.ground,
        [(blot, coat.patch) for blot in patches] if coat.patch else [],
        [(under, SHADE_TONE, 0.14)],
    )
    if lying:
        for stub, y_ in (
            ([(0.42, 0.22), (0.94, 0.13), (0.98, 0.0), (0.42, 0.0)], 0.26),
            ([(-0.66, 0.16), (-0.28, 0.1), (-0.26, 0.0), (-0.66, 0.0)], 0.3),
        ):
            _part(
                p,
                b,
                _smooth(stub, 1),
                shade(coat.socks, 0.92),
                [(_hooves(stub), (70, 64, 60))],
                y=y_,
            )
    else:
        if coat.udder:
            _part(p, b, UDDER, (226, 166, 156), bands=[(belly, (120, 60, 60), 0.15)], y=0.04)
            for tx in (-0.64, -0.46):
                _bar(p, b.at(tx, 0.1, 0.37), b.at(tx, 0.1, 0.29), 0.05 * metre, (206, 140, 132))
        for leg in (FRONT_LEG, HIND_LEG):
            _part(
                p,
                b,
                leg,
                coat.socks,
                [(_hooves(leg), (70, 64, 60))],
                [([(-1.2, 0.9), (0.9, 0.9), (0.9, 0.5), (-1.2, 0.5)], SHADE_TONE, 0.12)],
                y=0.18,
            )
    drop = 0.43 if lying else 0.0
    tail = [(-1.1, 1.26 - drop), (-1.15, 1.0 - drop), (-1.14, max(0.52 - drop, 0.12))]
    for (ax_, az), (bx_, bz) in pairwise(tail):
        _bar(p, b.at(ax_, 0.02, az), b.at(bx_, 0.02, bz), 0.07 * metre, shade(coat.ground, 0.86))
    tx, ty = b.at(-1.14, 0.02, max(0.47 - drop, 0.1))
    tuft = shade(coat.patch if coat.patch else coat.ground, 0.85)
    p.blob(tx - 0.06 * metre, ty - 0.1 * metre, tx + 0.06 * metre, ty + 0.06 * metre, tuft)
    blots = [
        (
            _set(MUZZLE, poll, angle),
            (200, 166, 156) if coat.head != PIEBALD_WHITE else (222, 180, 170),
        )
    ]
    if coat.blaze:
        blots.insert(0, (_set(BLAZE, poll, angle), PIEBALD_WHITE))
    _part(p, b, head, shade(coat.head, 1.08), lift=0.06 * metre)
    _part(
        p,
        b,
        head,
        coat.head,
        blots,
        [
            (
                _set([(-0.2, -0.08), (0.8, -0.08), (0.8, -0.4), (-0.2, -0.4)], poll, angle),
                SHADE_TONE,
                0.12,
            )
        ],
    )
    if coat.horns:
        for side in (-1, 1):
            base = b.at(poll[0] + 0.03, side * 0.07, poll[1] + 0.06)
            tip = b.at(poll[0] + 0.1, side * 0.2, poll[1] + 0.15)
            _bar(p, base, tip, 0.06 * metre, (226, 214, 186))
    _ear(p, b, poll, angle, 1, coat.head)


def _ear(
    p: Painter, b: Pose, poll: tuple[float, float], angle: float, side: int, colour: RGB
) -> None:
    """An ear sticking out sideways from the poll, on the far side (`side` -1) or the near one."""
    px, pz = poll[0] + 0.05 * math.cos(angle) - 0.02, poll[1] - 0.04
    root, tip = b.at(px, side * 0.08, pz), b.at(px - 0.06, side * 0.36, pz - 0.04)
    _bar(p, root, tip, 0.12 * b.metre, shade(colour, 0.88 if side < 0 else 1.0))
    if side > 0:
        mid = ((root[0] + 2 * tip[0]) / 3, (root[1] + 2 * tip[1]) / 3)
        r = 0.035 * b.metre
        p.blob(mid[0] - r, mid[1] - r * 0.6, mid[0] + r, mid[1] + r * 0.6, (206, 150, 140))


# Pigs -------------------------------------------------------------------------------------------


class Hide:
    """A pig's skin: its colour, its markings (plain, a white saddle over its shoulders, or black
    spots) and its ears (pricked up or lopped over its eyes)."""

    def __init__(self, skin: RGB, marks: str = "plain", ears: str = "prick") -> None:
        self.skin, self.marks, self.ears = skin, marks, ears


PIG_PINK: RGB = (236, 180, 168)
LARGE_WHITE = Hide(PIG_PINK, "plain", "prick")
SADDLEBACK = Hide((52, 48, 52), "saddle", "lop")
OLD_SPOT = Hide(PIG_PINK, "spots", "lop")
TAMWORTH = Hide((198, 120, 70), "plain", "prick")

PIG_BODY: Profile = _smooth(
    [
        (-0.66, 0.6),
        (-0.3, 0.72),
        (0.15, 0.74),
        (0.45, 0.68),
        (0.62, 0.55),
        (0.62, 0.36),
        (0.48, 0.25),
        (0.1, 0.21),
        (-0.35, 0.23),
        (-0.62, 0.3),
        (-0.75, 0.46),
    ],
    3,
)
PIG_LYING: Profile = _smooth(
    [
        (-0.68, 0.42),
        (-0.3, 0.52),
        (0.15, 0.54),
        (0.45, 0.5),
        (0.62, 0.4),
        (0.62, 0.18),
        (0.45, 0.04),
        (0.0, 0.02),
        (-0.45, 0.04),
        (-0.7, 0.14),
        (-0.78, 0.28),
    ],
    3,
)
PIG_HEAD: Profile = _smooth(
    [
        (0.0, 0.07),
        (0.2, 0.04),
        (0.33, -0.03),
        (0.36, -0.15),
        (0.27, -0.2),
        (0.06, -0.23),
        (-0.06, -0.12),
    ],
    2,
)
SNOUT: Profile = _smooth([(0.29, -0.01), (0.37, -0.02), (0.37, -0.16), (0.29, -0.17)], 1)
PIG_FRONT: Profile = [(0.28, 0.32), (0.46, 0.32), (0.44, 0.0), (0.32, 0.0)]
PIG_HIND: Profile = [(-0.6, 0.38), (-0.36, 0.38), (-0.4, 0.0), (-0.53, 0.0)]


def pig(
    p: Painter,
    x: float,
    y: float,
    hide: Hide,
    heading: float,
    pose: str,
    rng: random.Random,
    metre: float = BEAST,
) -> None:
    """A pig on (x, y), drawn twice its size (BEAST), 1.4 m long: a round barrel of a body with
    a full rump, short legs, a curled tail, a head running to a flat snout and ears pricked or
    lopped over its eyes; standing, rooting with its snout in the ground, or lying on its side;
    pink, ginger, black with a white saddle or pink with black spots."""
    b = Pose(x, y, heading, metre)
    lying = pose == "lie"
    body = PIG_LYING if lying else PIG_BODY
    _contact(p, b, -0.78, 0.7, 0.36, 0.34)
    skin = hide.skin
    blots: list[tuple[Profile, RGB]] = []
    if hide.marks == "saddle":
        top = 0.56 if lying else 0.76
        blots.append(
            ([(0.08, top + 0.1), (0.38, top + 0.1), (0.42, -0.1), (0.12, -0.1)], (238, 232, 224))
        )
    elif hide.marks == "spots":
        for _ in range(5):
            blots.append(
                (
                    _blot(
                        rng.uniform(-0.6, 0.45),
                        rng.uniform(0.3, 0.68) - (0.2 if lying else 0),
                        rng.uniform(0.07, 0.13),
                        rng.uniform(0.06, 0.1),
                        rng,
                    ),
                    (58, 52, 54),
                )
            )
    if lying:
        poll, angle = (0.56, 0.42), -0.25
    elif pose == "root":
        poll, angle = (0.56, 0.56), -0.95
    else:
        poll, angle = (0.56, 0.64), -0.32
    head = _set(PIG_HEAD, poll, angle)
    head_skin = skin
    if not lying:
        for leg, dx in ((PIG_FRONT, 0.06), (PIG_HIND, 0.05)):
            moved = _shifted(leg, dx)
            leg_skin = (238, 232, 224) if hide.marks == "saddle" and leg is PIG_FRONT else skin
            _part(p, b, moved, shade(leg_skin, 0.7), [(_hooves(moved), (90, 74, 66))], y=-0.16)
    back = 0.18 * metre
    _part(p, b, body, shade(skin, 1.08), [(bl, shade(t, 1.08)) for bl, t in blots], lift=back)
    if hide.ears == "lop":
        _pig_ear(p, b, poll, angle, -1, skin, hide)
    under = [
        (-1.0, 0.42 if not lying else 0.22),
        (1.0, 0.42 if not lying else 0.22),
        (1.0, -0.3),
        (-1.0, -0.3),
    ]
    _part(p, b, body, skin, blots, [(under, SHADE_TONE, 0.2)])
    if lying:
        for lx in (0.3, -0.45):
            _bar(p, b.at(lx, 0.22, 0.14), b.at(lx + 0.08, 0.5, 0.06), 0.1 * metre, shade(skin, 0.9))
            _bar(
                p,
                b.at(lx + 0.08, 0.48, 0.06),
                b.at(lx + 0.09, 0.53, 0.05),
                0.1 * metre,
                (90, 74, 66),
            )
    else:
        for leg in (PIG_FRONT, PIG_HIND):
            leg_skin = (238, 232, 224) if hide.marks == "saddle" and leg is PIG_FRONT else skin
            _part(
                p,
                b,
                leg,
                leg_skin,
                [(_hooves(leg), (90, 74, 66))],
                [([(-1, 0.4), (1, 0.4), (1, 0.18), (-1, 0.18)], SHADE_TONE, 0.15)],
                y=0.16,
            )
    tz = 0.44 if lying else 0.6
    cx_, cz_ = -0.74, tz
    curl = [
        b.at(cx_ - 0.05 * math.cos(t) - 0.02, 0.0, cz_ + 0.05 * math.sin(t))
        for t in [i * math.pi / 4 for i in range(9)]
    ]
    for a_, c_ in pairwise(curl):
        _bar(p, a_, c_, 0.04 * metre, shade(skin, 0.8))
    snout_tone = shade(head_skin if hide.marks != "saddle" else (70, 62, 64), 0.9)
    snout = (_set(SNOUT, poll, angle), (222, 150, 146) if hide.marks != "saddle" else (90, 80, 82))
    _part(
        p,
        b,
        head,
        head_skin,
        [snout],
        [
            (
                _set([(-0.2, -0.1), (0.5, -0.1), (0.5, -0.4), (-0.2, -0.4)], poll, angle),
                SHADE_TONE,
                0.14,
            )
        ],
    )
    del snout_tone
    nx_, ny_ = b.at(
        poll[0] + 0.36 * math.cos(angle) + 0.1 * math.sin(angle),
        0.06,
        poll[1] + 0.36 * math.sin(angle) - 0.09 * math.cos(angle),
    )
    r = 0.02 * metre
    p.blob(nx_ - r, ny_ - r, nx_ + r, ny_ + r, (110, 70, 70))
    _pig_ear(p, b, poll, angle, 1, skin, hide)


def _pig_ear(
    p: Painter, b: Pose, poll: tuple[float, float], angle: float, side: int, skin: RGB, hide: Hide
) -> None:
    """A pig's ear, pricked up and forward or lopped forward over its eye."""
    c, s = math.cos(angle), math.sin(angle)

    def on(a: float, bb: float, y: float) -> Point:
        return b.at(poll[0] + a * c - bb * s, y, poll[1] + a * s + bb * c)

    tone = shade(skin, 0.86 if side < 0 else 1.04)
    y = side * 0.1
    if hide.ears == "lop":
        pts = [
            on(0.0, 0.06, y),
            on(0.08, 0.08, y),
            on(0.24, -0.06, y + side * 0.03),
            on(0.12, -0.1, y + side * 0.02),
        ]
    else:
        pts = [on(0.0, 0.05, y), on(0.1, 0.07, y), on(0.12, 0.22, y + side * 0.02)]
    p.polygon(pts, tone)


# Poultry ----------------------------------------------------------------------------------------


class Plumage:
    """A bird's feathers: its body, its neck hackles, its tail, and flecks over it."""

    def __init__(
        self,
        body: RGB,
        neck: RGB | None = None,
        tail: RGB | None = None,
        fleck: RGB | None = None,
        sheen: RGB | None = None,
    ) -> None:
        self.body, self.neck, self.tail = body, neck or body, tail or shade(body, 0.8)
        self.fleck, self.sheen = fleck, sheen


WHITE_HEN = Plumage((248, 244, 234), tail=(236, 232, 222))
RUSSET_HEN = Plumage((156, 80, 40), (204, 132, 66), (96, 54, 32))
GOLDEN_HEN = Plumage((224, 170, 88), (238, 194, 116), (196, 138, 64))
BLACK_HEN = Plumage((42, 42, 46), tail=(34, 46, 40), sheen=(64, 104, 84))
SPECKLED_HEN = Plumage((226, 220, 206), fleck=(58, 56, 60))
SUSSEX_HEN = Plumage((246, 242, 232), (70, 68, 72), (52, 50, 54))
COCKEREL = Plumage((140, 54, 34), (226, 140, 46), (36, 66, 52), sheen=(62, 112, 84))

HEN_BODY: Profile = _smooth(
    [
        (-0.18, 0.3),
        (-0.04, 0.36),
        (0.1, 0.33),
        (0.18, 0.26),
        (0.16, 0.16),
        (0.07, 0.1),
        (-0.07, 0.1),
        (-0.17, 0.17),
    ],
    3,
)
HEN_DUST: Profile = _smooth(
    [(-0.22, 0.14), (0.0, 0.2), (0.18, 0.15), (0.2, 0.04), (0.0, 0.0), (-0.22, 0.02)], 3
)
HEN_TAIL: Profile = _smooth(
    [(-0.1, 0.3), (-0.2, 0.47), (-0.27, 0.46), (-0.24, 0.3), (-0.17, 0.2)], 2
)
COCK_TAIL: Profile = _smooth(
    [
        (-0.1, 0.34),
        (-0.16, 0.56),
        (-0.3, 0.62),
        (-0.42, 0.5),
        (-0.4, 0.34),
        (-0.34, 0.42),
        (-0.26, 0.48),
        (-0.22, 0.34),
        (-0.16, 0.22),
    ],
    2,
)


def hen(
    p: Painter,
    x: float,
    y: float,
    plumage: Plumage,
    heading: float,
    pose: str,
    rng: random.Random,
    metre: float = 2 * BEAST,
) -> None:
    """A hen on (x, y), drawn four times her size (twice BEAST) so she shows: a plump body, her
    tail held up, a red comb and wattles and a yellow beak and legs; pecking at the ground,
    standing up to look about, dust-bathing low in a scrape, or, with `pose` "cock", a cockerel
    standing tall with a big comb, bright hackles and a sweeping dark tail."""
    cock = pose == "cock"
    m = metre * (1.2 if cock else 1.0)
    b = Pose(x, y, heading, m)
    dust = pose == "dust"
    _contact(p, b, -0.24, 0.2, 0.14, 0.3)
    if not dust:
        for dy, dx in ((-0.05, 0.02), (0.05, -0.02)):
            leg_top, foot = b.at(dx, dy, 0.13), b.at(dx + 0.02, dy, 0.0)
            _bar(p, leg_top, foot, 0.035 * m, (222, 170, 64))
            _bar(p, foot, b.at(dx + 0.07, dy, 0.0), 0.03 * m, (222, 170, 64))
    body = HEN_DUST if dust else (_shifted(HEN_BODY, 0.0, 0.04) if cock else HEN_BODY)
    tail = COCK_TAIL if cock else HEN_TAIL
    if not dust:
        _part(
            p,
            b,
            tail,
            plumage.tail,
            [],
            [([(-0.5, 0.36), (0, 0.36), (0, 0.0), (-0.5, 0.0)], SHADE_TONE, 0.15)],
        )
    blots: list[tuple[Profile, RGB]] = []
    if plumage.fleck is not None:
        for _ in range(10):
            blots.append(
                (
                    _blot(rng.uniform(-0.16, 0.14), rng.uniform(0.13, 0.33), 0.022, 0.018, rng, 5),
                    plumage.fleck,
                )
            )
    if plumage.sheen is not None:
        blots.append((_blot(-0.04, 0.31, 0.1, 0.035, rng, 7), plumage.sheen))
    if cock:
        blots.append((_blot(-0.06, 0.3, 0.12, 0.06, rng, 7), (176, 72, 36)))
        blots.append((_blot(0.08, 0.17, 0.09, 0.08, rng, 7), (40, 40, 44)))
    _part(
        p,
        b,
        body,
        plumage.body,
        blots,
        [
            ([(-0.4, 0.2), (0.4, 0.2), (0.4, -0.1), (-0.4, -0.1)], SHADE_TONE, 0.18),
            ([(-0.4, 0.5), (0.4, 0.5), (0.4, 0.3), (-0.4, 0.3)], LIGHT_TONE, 0.12),
        ],
    )
    if pose == "peck":
        head = (0.22, 0.1)
    elif dust:
        head = (0.2, 0.12)
    elif cock:
        head = (0.17, 0.52)
    else:
        head = (0.18, 0.44)
    neck = _smooth(
        [
            (0.04, 0.34 if not dust else 0.18),
            (head[0] - 0.02, head[1] + 0.04),
            (head[0] + 0.03, head[1] - 0.03),
            (0.16, 0.22 if not dust else 0.1),
        ],
        1,
    )
    _part(p, b, neck, plumage.neck)
    hx, hy = b.at(head[0], 0.0, head[1])
    r = 0.05 * m
    p.blob(hx - r, hy - r, hx + r, hy + r * 0.9, plumage.neck)
    comb = 0.05 * m * (1.6 if cock else 1.0)
    p.blob(hx - comb * 0.9, hy - r - comb * 0.9, hx + comb * 0.6, hy - r * 0.4, (206, 38, 34))
    fx, fy = b.at(head[0] + 0.06, 0.0, head[1] - 0.01)
    bx, by = b.at(head[0] + 0.11, 0.0, head[1] - 0.02)
    _bar(p, (fx, fy), (bx, by), 0.035 * m, (232, 180, 60))
    wx, wy = b.at(head[0] + 0.05, 0.0, head[1] - 0.06)
    p.blob(
        wx - 0.02 * m,
        wy - 0.025 * m,
        wx + 0.02 * m,
        wy + 0.03 * m * (1.6 if cock else 1.0),
        (200, 36, 32),
    )
    if dust:
        for _ in range(3):
            dx_, dy_ = b.at(rng.uniform(-0.3, 0.3), rng.uniform(0.1, 0.25), 0.02)
            rr = rng.uniform(0.03, 0.06) * m
            _oval_glaze(p, dx_ - rr, dy_ - rr * 0.5, dx_ + rr, dy_ + rr * 0.5, (206, 186, 146), 0.6)


# Cattle's buildings -----------------------------------------------------------------------------


def _red_barn(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """The cattle barn 20 by 11 m: walls of red boards and battens on a concrete plinth, white
    corner boards and eaves, two great sliding doors white-framed and cross-braced along its
    side and a third in its gable under a hayloft door and a hay hood, small four-pane windows,
    a roof of grey sheet with a white louvred cupola on its ridge."""
    long, deep, high, rise = 20.0, 11.0, 4.6, 4.2
    g = Frame(*f.at(u, v))
    _cast(p, g, (0, long, 0, deep), high + rise * 0.7)
    lit, side = _hall(p, g, (0, long, 0, deep), 0, high, BARN_RED)
    for face, width in ((lit, long), (side, deep)):
        s = 0.25
        while s < width - 0.1:
            _rod(p, face, (s, 0.6), (s, high - 0.25), 0.07, shade(BARN_RED, 0.84))
            s += 0.5
        _streaks(p, face, width, high - 0.3, rng, BARN_RED, int(width * 0.9))
        _pane(p, face, 0, width, 0, 0.6, CONCRETE)
        _pane(p, face, 0, width, 0.55, 0.62, CONCRETE, k=1.12)
        _pane(p, face, 0, width, high - 0.3, high, BARN_TRIM)
        for s0, s1 in ((0, 0.22), (width - 0.22, width)):
            _pane(p, face, s0, s1, 0.6, high, BARN_TRIM)
    for s in (5.2, 14.8):
        _sliding_door(p, lit, s, 4.0, 3.9)
    for s in (1.6, 10.0, 18.4):
        _barn_window(p, lit, s, 2.5)
    _sliding_door(p, side, deep / 2, 3.6, 3.7)

    def gable(wall: Wall) -> None:
        z0 = high + 0.4
        _pane(p, side, deep / 2 - 0.9, deep / 2 + 0.9, z0, z0 + 1.8, BARN_TRIM)
        _pane(p, side, deep / 2 - 0.75, deep / 2 + 0.75, z0 + 0.12, z0 + 1.68, shade(BARN_RED, 0.8))
        _rod(p, side, (deep / 2 - 0.75, z0 + 0.12), (deep / 2 + 0.75, z0 + 1.68), 0.12, BARN_TRIM)
        _rod(p, side, (deep / 2 + 0.75, z0 + 0.12), (deep / 2 - 0.75, z0 + 1.68), 0.12, BARN_TRIM)
        apex = wall.apex or high
        p.polygon(
            [
                side.at(deep / 2 - 0.9, apex - 0.5, 0),
                side.at(deep / 2 + 0.9, apex - 0.5, 0),
                side.at(deep / 2, apex + 0.2, 1.2),
            ],
            shade(BARN_RED, 0.9),
        )
        _rod(p, side, (deep / 2, apex - 0.3), (deep / 2, apex - 0.3), 0.15, BARN_TRIM, 1.2)

    roof = _gable_roof(
        p,
        g,
        long,
        deep,
        high,
        rise,
        BARN_ROOF,
        "seam",
        BARN_RED,
        rng,
        eave=0.5,
        verge=0.4,
        dress_gable=gable,
        board=BARN_TRIM,
    )
    _moss(p, g, roof, rng, 26)
    _cupola(p, g, long / 2, deep / 2, high + rise)


def _sliding_door(p: Painter, face: Face, s: float, wide: float, tall: float) -> None:
    """A big sliding barn door `wide` across centred `s` along a wall, `tall` high: dark boards
    in a white frame braced with a white cross, hung from a rail along the top."""
    s0, s1 = s - wide / 2, s + wide / 2
    _rod(p, face, (s0 - 0.4, tall + 0.2), (s1 + 0.4, tall + 0.2), 0.1, shade(STEEL, 1.2))
    _pane(p, face, s0, s1, 0, tall, BARN_TRIM)
    for a, b in ((s0 + 0.15, s - 0.06), (s + 0.06, s1 - 0.15)):
        _pane(p, face, a, b, 0.15, tall - 0.15, shade(BARN_RED, 0.86))
        _rod(p, face, (a, 0.15), (b, tall - 0.15), 0.14, BARN_TRIM)
        _rod(p, face, (b, 0.15), (a, tall - 0.15), 0.14, BARN_TRIM)
        _rod(p, face, (a, tall / 2), (b, tall / 2), 0.12, BARN_TRIM)


def _barn_window(p: Painter, face: Face, s: float, z: float) -> None:
    """A small window of four panes in a white frame."""
    _casement(p, face, s, z, z + 0.9, 0.9, BARN_RED, BARN_TRIM, bars="cross", sill=None)


def _cupola(p: Painter, g: Frame, u: float, v: float, ridge: float) -> None:
    """A white louvred cupola on a roof's ridge over (u, v), under a little roof of its own,
    with a weathervane on it."""
    x, y = g.at(u, v, ridge - 0.5)
    top = p.hall(x, y, 1.5 * M, 1.5 * M, 1.5 * M, BARN_TRIM, None)
    left, front, right, _ = top
    for t in (0.3, 0.5, 0.7):
        for a, b in ((left, front), (front, right)):
            p.line(
                [
                    (a[0] + (b[0] - a[0]) * 0.2, a[1] + (b[1] - a[1]) * 0.2 + t * 1.1 * M),
                    (a[0] + (b[0] - a[0]) * 0.8, a[1] + (b[1] - a[1]) * 0.8 + t * 1.1 * M),
                ],
                shade(BARN_TRIM, 0.62),
            )
    p.gable(top, 0.9 * M, BARN_ROOF, BARN_TRIM)
    vx, vy = g.at(u, v, ridge + 1.9)
    _bar(p, (vx, vy), (vx, vy - 1.3 * M), 0.06 * M, (60, 58, 56))
    _bar(p, (vx - 0.6 * M, vy - 1.0 * M), (vx + 0.6 * M, vy - 1.0 * M), 0.08 * M, (60, 58, 56))
    p.polygon(
        [
            (vx + 0.6 * M, vy - 1.15 * M),
            (vx + 0.85 * M, vy - 1.0 * M),
            (vx + 0.6 * M, vy - 0.85 * M),
        ],
        (60, 58, 56),
    )


def _silo(p: Painter, f: Frame, u: float, v: float, r: float, tall: float) -> None:
    """A tower silo of concrete staves `r` metres round and `tall` high, bound in steel hoops,
    under a domed metal roof, with a chute down its front and a caged ladder up its side."""
    x, y = f.at(u, v)
    w = r * math.sqrt(2) * M
    _oval_glaze(p, x - w * 0.6, y - w * 0.4, x + w * 2.6, y + w * 0.7, CAST, 0.3)
    _turned(p, x, y, [(0, w), (tall * M, w)], SILO)
    z = 0.9
    while z < tall - 0.3:
        hoop = _arc(x, y, w, z * M)
        for a, b in pairwise(hoop):
            _bar(p, a, b, 0.05 * M, shade(SILO, 0.72))
        z += 0.75
    _turned(
        p,
        x,
        y - tall * M,
        [(0, w * 1.04), (0.5 * M, w * 0.92), (1.1 * M, w * 0.64), (1.5 * M, w * 0.3), (1.7 * M, 0)],
        SILO_DOME,
    )
    cx = x - w * 0.25
    p.polygon(
        [
            (cx - 0.4 * M, y + w * 0.47),
            (cx + 0.4 * M, y + w * 0.49),
            (cx + 0.4 * M, y - tall * M + w * 0.49),
            (cx - 0.4 * M, y - tall * M + w * 0.47),
        ],
        shade(SILO, 0.9),
    )
    p.line(
        [(cx - 0.4 * M, y + w * 0.47), (cx - 0.4 * M, y - tall * M + w * 0.47)], shade(SILO, 0.66)
    )
    lx = x - w * 0.86
    for dx in (-0.18, 0.18):
        _bar(
            p, (lx + dx * M, y + w * 0.26), (lx + dx * M, y - tall * M + w * 0.26), 0.05 * M, STEEL
        )
    z = 2.2
    while z < tall:
        hoop_y = y - z * M + w * 0.26
        p.ellipse(lx - 0.45 * M, hoop_y - 0.2 * M, lx + 0.45 * M, hoop_y + 0.2 * M, STEEL)
        z += 1.0


def _bale_stack(p: Painter, face: Face, s0: float, s1: float, z0: float, z1: float) -> None:
    """The ends of small hay bales stacked in courses on a wall's face, every joint staggered."""
    z, row = z0, 0
    while z < z1 - 0.05:
        top = min(z + 0.45, z1)
        _rod(p, face, (s0, top), (s1, top), 0.05, shade(HAY, 0.7))
        s = s0 + (0.55 if row % 2 else 0)
        while s < s1 - 0.1:
            _rod(p, face, (s, z), (s, top), 0.04, shade(HAY, 0.72))
            s += 1.1
        z, row = top, row + 1


def _hay_barn(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """A Dutch barn 10 by 7 m: an arched roof of green sheet on steel posts, open on every side
    over hay stacked in bales nearly to its roof."""
    long, deep, high = 10.0, 7.0, 5.0
    g = Frame(*f.at(u, v))
    _cast(p, g, (0, long, 0, deep), high + 1.5)
    stack = (0.5, long - 0.6, 0.8, deep - 0.4)
    lit, side = _hall(p, g, stack, 0, high - 0.4, HAY, shade(HAY, 1.12))
    _bale_stack(p, lit, 0, stack[1] - stack[0], 0, high - 0.4)
    _bale_stack(p, side, 0, stack[3] - stack[2], 0, high - 0.4)
    for _ in range(5):
        x, y = g.at(rng.uniform(0.6, long - 0.6), rng.uniform(-0.5, 0.6))
        _oval_glaze(p, x - 0.4 * M, y - 0.1 * M, x + 0.4 * M, y + 0.15 * M, shade(HAY, 1.05), 0.8)
    for s in (0.0, long / 3, 2 * long / 3, long):
        _bar(p, g.at(s, 0, 0), g.at(s, 0, high), 0.22 * M, STEEL)
    for t in (deep / 2, deep):
        _bar(p, g.at(long, t, 0), g.at(long, t, high), 0.22 * M, shade(STEEL, SHADED))
    top = (g.at(0, 0, high), g.at(long, 0, high), g.at(long, deep, high), g.at(0, deep, high))
    _vault(p, top, 2.2 * M, DUTCH_ROOF, HAY, ribs=(0.2, 0.4, 0.6, 0.8))


def _round_bale(p: Painter, f: Frame, u: float, v: float, r: float = 0.75) -> None:
    """A round bale of hay 1.2 m long lying on its side, its rolled end to the light."""
    x0, y0 = f.at(u, v + 1.2, r)
    x1, y1 = f.at(u, v, r)
    w = r * M
    for k in range(6):
        t = k / 5
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        p.blob(x - w * 0.62, y - w, x + w * 0.62, y + w, shade(HAY, 0.8 + 0.08 * t))
    face = Face(f, u, v, True)
    _disc(p, face, 0, r, r * 0.95, HAY, k=1.08)
    for q in (0.65, 0.35):
        ring = [
            face.at(q * r * math.cos(a), r + q * r * math.sin(a))
            for a in [2 * math.pi * i / 12 for i in range(13)]
        ]
        p.line(ring, shade(HAY, 0.82))


def _ring_feeder(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """A round bale standing in a ring feeder of galvanised bars, 2.5 m across and drawn half as
    big again so it shows among the cattle (BEAST), hay pulled out and trodden round it."""
    k = 1.5
    x, y = f.at(u, v)
    w = 1.25 * k * math.sqrt(2) * M
    _oval_glaze(p, x - w * 1.1, y - w * 0.4, x + w * 1.4, y + w * 0.6, CAST, 0.25)
    for _ in range(26):
        a, d = rng.uniform(0, 2 * math.pi), rng.uniform(0.8, 1.4)
        _fleck(
            p,
            x + w * d * math.cos(a),
            y + w / 2 * d * math.sin(a),
            shade(HAY, rng.uniform(0.8, 1.05)),
            0.16,
        )
    for i in range(9):
        a = math.pi + math.pi * i / 8
        px, py = x + w * math.cos(a), y + w / 2 * math.sin(a)
        _bar(p, (px, py), (px, py - 1.05 * k * M), 0.07 * k * M, shade(GALVANISED, 0.78))
    b = 0.85 * k * math.sqrt(2) * M
    _turned(
        p, x, y, [(0, b), (1.1 * k * M, b * 0.98), (1.25 * k * M, b * 0.8)], HAY, shade(HAY, 1.1)
    )
    top_y = y - 1.25 * k * M
    for q in (0.55, 0.3):
        p.line(
            _arc(x, top_y, b * 0.8 * q, 0) + _arc(x, top_y, b * 0.8 * q, 0)[:1], shade(HAY, 0.86)
        )
    for z in (0.95, 0.5):
        for a, c in pairwise(_arc(x, y, w, z * k * M)):
            _bar(p, a, c, 0.1 * k * M, GALVANISED)
    for i in range(9):
        a = math.pi * i / 8
        px, py = x + w * math.cos(a), y + w / 2 * math.sin(a)
        _bar(p, (px, py), (px, py - 1.05 * k * M), 0.08 * k * M, GALVANISED)


def _water_trough(p: Painter, f: Frame, u: float, v: float, long: float = 4.0) -> None:
    """A galvanised water trough `long` m long, drawn half as big again as it stands so it
    shows among the cattle (BEAST), full to its rim and fed by a pipe with its ballcock box."""
    deep, high = 1.3, 1.0
    g = Frame(*f.at(u, v))
    _cast(p, g, (0, long, 0, deep), high)
    lit, side = _hall(p, g, (0, long, 0, deep), 0, high, GALVANISED, shade(WATER, 0.9))
    for face, width in ((lit, long), (side, deep)):
        _pane(p, face, 0, width, 0, 0.12, shade(GALVANISED, 0.7))
        _pane(p, face, 0, width, high - 0.14, high, GALVANISED, k=1.18)
        _rod(p, face, (0, 0.5), (width, 0.5), 0.05, shade(GALVANISED, 0.82))
    a = g.at
    p.polygon(
        [
            a(0.12, 0.12, high),
            a(long - 0.12, 0.12, high),
            a(long - 0.12, deep - 0.12, high),
            a(0.12, deep - 0.12, high),
        ],
        WATER,
    )
    x, y = a(0.6, 0.5, high)
    p.blob(x, y - 0.12 * M, x + 1.6 * M, y + 0.12 * M, shade(WATER, 1.4))
    _hall(
        p, g, (long - 0.1, long + 0.6, 0.2, 0.9), 0, high + 0.15, shade(GALVANISED, 0.9), GALVANISED
    )


# Pigs' buildings -------------------------------------------------------------------------------

PIG_WALL: RGB = (232, 188, 176)

PIG_ROOF: RGB = (176, 86, 60)

ARK_TIN: RGB = (178, 182, 184)

PLY: RGB = (168, 134, 92)

WIRE: RGB = (236, 232, 222)


def _ark(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """A pig ark: a half-round hut 3.2 m long and 2.4 m wide of corrugated tin bent over low
    sides, its back closed and its front of boards with a low doorway onto a spill of straw."""
    long, r = 3.2, 1.2
    g = Frame(*f.at(u, v))
    _cast(p, g, (0, long, 0, 2 * r), 1.3)
    steps = 10
    rim = [
        (r - r * math.cos(math.pi * i / steps), 0.15 + 1.15 * math.sin(math.pi * i / steps))
        for i in range(steps + 1)
    ]
    for i in reversed(range(steps)):
        (va, za), (vb, zb) = rim[i], rim[i + 1]
        mid = math.pi * (i + 0.5) / steps
        tone = 1.12 - 0.42 * mid / math.pi
        p.polygon(
            [g.at(0, va, za), g.at(long, va, za), g.at(long, vb, zb), g.at(0, vb, zb)],
            shade(ARK_TIN, tone),
        )
        _bar(p, g.at(0, va, za), g.at(long, va, za), 0.04 * M, shade(ARK_TIN, tone * 0.82))
    for s in (0.05, long - 0.05):
        _bar(p, g.at(s, 0, 0), g.at(s, 0, 0.18), 0.12 * M, shade(PLY, 0.8))
    _pane(p, Face(g, 0, 0, True), 0, long, 0, 0.18, PLY, k=0.8)
    end = Face(g, long, 0, False)
    p.polygon([end.at(vv, zz) for vv, zz in [(0, 0), *rim, (2 * r, 0)]], end.tone(PLY))
    for vv in (0.6, 1.2, 1.8):
        top = 0.15 + 1.15 * math.sin(math.acos((r - vv) / r))
        _rod(p, end, (vv, 0), (vv, top - 0.05), 0.04, shade(PLY, 0.75))
    door = [
        end.at(r + 0.45 * math.cos(math.pi * i / 8), 0.65 * math.sin(math.pi * i / 8))
        for i in range(9)
    ]
    p.polygon(door, (40, 32, 28))
    p.soft([_round(g, long + 0.5, r, 0.9)], shade(STRAW, 0.85), 0.55, 0.4)
    for _ in range(34):
        a, d = rng.uniform(-1.3, 1.3), rng.uniform(0, 1) ** 0.7
        sx, sy = g.at(long + 0.2 + 1.3 * d * math.cos(a), r + 1.3 * d * math.sin(a))
        _fleck(p, sx, sy, shade(STRAW, rng.uniform(0.72, 1.1)), 0.13)
    for vv in (0.3, 2.1):
        _fleck(p, *end.at(vv, 0.05, 0.1), shade(STRAW, 0.9), 0.2)


def _wallow(p: Painter, f: Frame, u: float, v: float, r: float, rng: random.Random) -> None:
    """A wallow: a hollow rooted out `r` metres across, churned wet mud round puddles of brown
    water with the sky shining in them."""
    lobes = [
        (u + rng.uniform(-0.4, 0.4) * r, v + rng.uniform(-0.4, 0.4) * r, r * rng.uniform(0.55, 0.8))
        for _ in range(4)
    ]
    _herd_lay(p, f, [(a, b, c * 1.35) for a, b, c in lobes], "mud", 8, 0.92, 0.35)
    for a, b, c in lobes:
        _oval_glaze(p, *_round(f, a, b, c), shade(WET_MUD, 0.9), 0.55)
    for a, b, c in lobes[:3]:
        left, top, right, bottom = _round(f, a + 0.1 * c, b - 0.1 * c, c * 0.62)
        _oval_glaze(p, left, top, right, bottom, (104, 92, 76), 0.88)
        _oval_glaze(
            p,
            left + (right - left) * 0.15,
            top + (bottom - top) * 0.2,
            left + (right - left) * 0.55,
            top + (bottom - top) * 0.55,
            (150, 156, 156),
            0.55,
        )
    for _ in range(10):
        a, d = rng.uniform(0, 2 * math.pi), rng.uniform(1.0, 1.5)
        x, y = f.at(u + r * d * math.cos(a), v + r * d * math.sin(a))
        _fleck(p, x, y, shade(MUD, rng.choice((0.7, 1.25))), 0.22)


def _pig_feeder(p: Painter, f: Frame, u: float, v: float) -> None:
    """A round galvanised feeder on the ground with pig nuts in its pan."""
    x, y = f.at(u, v)
    w = 0.7 * math.sqrt(2) * M
    _oval_glaze(p, x - w, y - w * 0.4, x + w * 1.4, y + w * 0.6, CAST, 0.25)
    _turned(
        p,
        x,
        y,
        [(0, w), (0.25 * M, w), (0.3 * M, w * 0.5), (1.0 * M, w * 0.45)],
        GALVANISED,
        shade(GALVANISED, 1.15),
    )
    p.blob(x - w * 0.9, y - 0.32 * M, x + w * 0.9, y - 0.1 * M, (150, 120, 82))


def _poly_fence(p: Painter, f: Frame, start: tuple[float, float], end: tuple[float, float]) -> None:
    """An electric fence from `start` to `end` (u, v): white tread-in posts every 3.5 m and two
    strands of white wire."""
    (u0, v0), (u1, v1) = start, end
    long = math.hypot(u1 - u0, v1 - v0)
    posts = max(1, round(long / 3.5))
    tone = 1.0 if abs(u1 - u0) >= abs(v1 - v0) else SHADED
    for k in range(posts + 1):
        t = k / posts
        a = f.at(u0 + (u1 - u0) * t, v0 + (v1 - v0) * t)
        _bar(p, a, (a[0], a[1] - 0.8 * M), 0.07 * M, shade(WIRE, 0.9 * tone))
    for z in (0.3, 0.62):
        _bar(p, f.at(u0, v0, z), f.at(u1, v1, z), 0.04 * M, shade(WIRE, 0.95 * tone))


def _front_gabled(
    p: Painter,
    g: Frame,
    wide: float,
    long: float,
    high: float,
    rise: float,
    roof: RGB,
    cover: str,
    wall: RGB,
    rng: random.Random,
    eave: float = 0.35,
    verge: float = 0.3,
    board: RGB | None = None,
) -> Roof:
    """A gable roof over a block `wide` across its lit wall and `long` back, its ridge running
    back from the lit wall, so that wall rises into the gable."""
    k = rise / (wide / 2)
    ze, zt = high - eave * k, high + rise
    run, deep = long + 2 * verge, wide / 2 + eave
    right = Slope((wide + eave, -verge, ze), (0, 1), (-1, 0), k, run, ((0, deep), (run, deep)))
    left = Slope((-eave, long + verge, ze), (0, -1), (1, 0), k, run, ((0, deep), (run, deep)))
    face = Face(g, 0, 0, True)
    _roof_plane(p, g, left, shade(roof, 0.84), cover, rng)
    p.polygon([face.at(0, high - 0.05), face.at(wide, high - 0.05), face.at(wide / 2, zt)], wall)
    _verge_shadow(p, Wall(face, wide, high, zt))
    _strip(p, g, left, run - verge, run, shade(roof, 0.84))
    _roof_plane(p, g, right, shade(roof, SHADED), cover, rng)
    _caps(p, g, right, shade(roof, SHADED))
    edge = board or shade(roof, 0.55)
    _band(p, g, [(-eave, -verge, ze), (wide / 2, -verge, zt), (wide + eave, -verge, ze)], 0.2, edge)
    return Roof((right, left))


def _sty(p: Painter, f: Frame, u: float, v: float, long: float, rng: random.Random) -> list[float]:
    """The sty, 7 m across and `long` back, its gable to the front: low walls washed pink on a
    tarred plinth under a roof of red pantiles with vents along its ridge, a door and a window in
    its gable, and along its shaded side a low door into each pen opening on a walled run of
    concrete. Returns where along it the runs lie."""
    wide, high, rise = 7.0, 2.4, 2.2
    g = Frame(*f.at(u, v))
    _cast(p, g, (0, wide, 0, long), high + rise * 0.6)
    lit, side = _hall(p, g, (0, wide, 0, long), 0, high, PIG_WALL)
    for face, width in ((lit, wide), (side, long)):
        _pane(p, face, 0, width, 0, 0.45, (70, 62, 58))
        _pane(p, face, 0, width, high - 0.15, high, shade(PIG_WALL, 0.86))
    _door(p, lit, 2.2, 1.1, 0, 2.0, PIG_WALL, (96, 110, 92), (226, 220, 206), planks=True)
    _casement(p, lit, 5.0, 1.0, 1.8, 0.8, PIG_WALL, (226, 220, 206), bars="cross")
    pens = max(1, round(long / 3.4))
    runs = [long * (k + 0.5) / pens for k in range(pens)]
    for s in runs:
        _pane(p, side, s - 0.45, s + 0.45, 0, 1.3, (60, 46, 40))
        _pane(p, side, s - 0.45, s - 0.38, 0, 1.3, (96, 110, 92))
        _casement(
            p, side, s + 1.05, 1.3, 1.85, 0.6, PIG_WALL, (226, 220, 206), bars="none", sill=None
        )
    roof = _front_gabled(
        p, g, wide, long, high, rise, PIG_ROOF, "pantile", PIG_WALL, rng, board=shade(PIG_ROOF, 0.6)
    )
    for t in (0.25, 0.5, 0.75):
        vx = long * t
        x, y = g.at(wide / 2, vx, high + rise - 0.1)
        top = p.hall(x, y, 0.9 * M, 1.2 * M, 0.7 * M, shade(PIG_WALL, 0.92), None)
        p.gable(top, 0.4 * M, shade(PIG_ROOF, 0.85), shade(PIG_WALL, 0.92))
    _moss(p, g, roof, rng, 18, OCHRE_LICHEN)
    return runs


def _straw_stack(
    p: Painter, f: Frame, u: float, v: float, long: float, deep: float, high: float
) -> None:
    """A stack of small bales of straw `long` by `deep`, `high` tall, under a weighted tarpaulin."""
    g = Frame(*f.at(u, v))
    _cast(p, g, (0, long, 0, deep), high)
    lit, side = _hall(p, g, (0, long, 0, deep), 0, high, STRAW, shade(STRAW, 1.1))
    for face, width in ((lit, long), (side, deep)):
        z, row = 0.0, 0
        while z < high - 0.1:
            _rod(p, face, (0, z + 0.45), (width, z + 0.45), 0.05, shade(STRAW, 0.7))
            s = 0.55 if row % 2 else 0.0
            while s < width - 0.1:
                _rod(p, face, (s, z), (s, z + 0.45), 0.04, shade(STRAW, 0.72))
                s += 1.1
            z, row = z + 0.45, row + 1
    tarp = (70, 92, 74)
    a = g.at
    p.polygon([a(0, 0, high), a(long, 0, high), a(long, deep, high), a(0, deep, high)], tarp)
    p.polygon(
        [a(0, 0, high), a(long, 0, high), a(long, 0, high - 0.6), a(0, 0, high - 0.6)],
        shade(tarp, 0.9),
    )
    p.polygon(
        [a(long, 0, high), a(long, deep, high), a(long, deep, high - 0.6), a(long, 0, high - 0.6)],
        shade(tarp, 0.7),
    )
    for s in (0.6, long / 2, long - 0.6):
        x, y = a(s, 0, high - 0.7)
        p.ellipse(x - 0.25 * M, y - 0.2 * M, x + 0.25 * M, y + 0.15 * M, (40, 40, 42))


def _feed_bin(
    p: Painter, f: Frame, u: float, v: float, tall: float, colour: RGB = GALVANISED
) -> None:
    """A feed bin: a corrugated steel tank `tall` high on four legs, a cone under it running down
    to the auger and a cone on top with its lid, a ladder up its side."""
    x, y = f.at(u, v)
    w = 1.2 * math.sqrt(2) * M
    legs = 1.6
    _oval_glaze(p, x - w * 0.5, y - w * 0.3, x + w * 2.4, y + w * 0.7, CAST, 0.3)
    for dx, dy in ((-0.8, -0.1), (0.8, -0.1)):
        _bar(p, (x + dx * w, y + dy * w), (x + dx * w, y - legs * M - 0.2 * M), 0.12 * M, STEEL)
    _turned(p, x, y - legs * M, [(0, 0.15 * w), (1.0 * M, w)], shade(colour, 0.95))
    for dx, dy in ((-0.75, 0.3), (0.75, 0.3)):
        _bar(p, (x + dx * w, y + dy * w), (x + dx * w, y - legs * M), 0.12 * M, shade(STEEL, 1.1))
    _bar(p, (x, y - 0.2 * M), (x + 0.6 * w, y - legs * M + 0.2 * M), 0.12 * M, STEEL)
    body = tall - legs - 2.2
    base = y - (legs + 1.0) * M
    _turned(p, x, base, [(0, w), (body * M, w)], colour)
    z = 0.4
    while z < body:
        for a, b in pairwise(_arc(x, base, w, z * M)):
            _bar(p, a, b, 0.04 * M, shade(colour, 0.78))
        z += 0.35
    _turned(
        p,
        x,
        base - body * M,
        [(0, w * 1.02), (1.1 * M, w * 0.2), (1.2 * M, 0)],
        shade(colour, 1.08),
    )
    lx = x - w * 0.9
    for dx in (-0.15, 0.15):
        _bar(p, (lx + dx * M, y - legs * M), (lx + dx * M, base - body * M), 0.04 * M, STEEL)


# Poultry's buildings ---------------------------------------------------------------------------

HOUSE_WHITE: RGB = (240, 236, 226)

HEN_ROOF: RGB = (178, 58, 44)

COOP_GREEN: RGB = (92, 122, 84)

MESH: RGB = (176, 182, 186)

GOLD: RGB = (226, 176, 60)

COMB: RGB = (210, 40, 36)


def _henhouse(p: Painter, f: Frame, u: float, v: float, long: float, rng: random.Random) -> None:
    """The henhouse, `long` by 6.5 m, raised on brick piers: walls of white weatherboards, a
    row of windows under the eaves, pop-holes with their slides and slatted ramps down to the
    run, a door in its gable, a red roof of sheet with ventilators along its ridge and a gilt
    cockerel turning on it."""
    deep, high, rise, raised = 6.5, 2.6, 2.0, 0.5
    g = Frame(*f.at(u, v))
    _cast(p, g, (0, long, 0, deep), high + rise * 0.6)
    for s in [0.2 + (long - 0.4) * k / 8 for k in range(9)]:
        _hall(p, g, (s - 0.2, s + 0.2, 0.1, 0.5), 0, raised, (150, 88, 66), (160, 96, 72))
    _pane(p, Face(g, 0, 0.3, True), 0, long, 0, raised, (52, 46, 40))
    lit, side = _hall(p, g, (0, long, 0, deep), raised, high, HOUSE_WHITE)
    for face, width in ((lit, long), (side, deep)):
        _boarding_lines(p, face, width, raised, high)
        _pane(p, face, 0, width, high - 0.2, high, shade(HOUSE_WHITE, 0.9))
    holes = [long * (k + 0.5) / 6 for k in range(6)]
    for s in holes:
        _pane(p, lit, s - 0.22, s + 0.22, raised + 0.05, raised + 0.55, (44, 36, 32))
        _pane(p, lit, s + 0.22, s + 0.62, raised + 0.05, raised + 0.6, (168, 140, 100))
        x0, y0 = lit.at(s - 0.25, raised + 0.02)
        x1, y1 = lit.at(s + 0.25, raised + 0.02)
        x2, y2 = g.at(s + 0.25, -1.6, 0)
        x3, y3 = g.at(s - 0.25, -1.6, 0)
        p.polygon([(x0, y0), (x1, y1), (x2, y2), (x3, y3)], (176, 140, 96))
        for k in range(1, 5):
            t = k / 5
            _bar(
                p,
                (x0 + (x3 - x0) * t, y0 + (y3 - y0) * t),
                (x1 + (x2 - x1) * t, y1 + (y2 - y1) * t),
                0.05 * M,
                (128, 100, 70),
            )
    for k in range(9):
        s = long * (k + 0.5) / 9
        _pane(p, lit, s - 0.6, s + 0.6, high - 1.0, high - 0.45, (76, 90, 104))
        _pane(p, lit, s - 0.6, s + 0.6, high - 0.5, high - 0.45, shade(HOUSE_WHITE, 1.05))
    _door(
        p,
        side,
        deep / 2,
        0.9,
        raised,
        1.8,
        HOUSE_WHITE,
        (110, 130, 100),
        (226, 220, 206),
        planks=True,
    )
    roof = _gable_roof(
        p,
        g,
        long,
        deep,
        high,
        rise,
        HEN_ROOF,
        "seam",
        HOUSE_WHITE,
        rng,
        eave=0.4,
        verge=0.3,
        board=HOUSE_WHITE,
    )
    _moss(p, g, roof, rng, 20, OCHRE_LICHEN)
    for t in (0.2, 0.5, 0.8):
        x, y = g.at(long * t, deep / 2, high + rise - 0.15)
        top = p.hall(x, y, 1.0 * M, 1.0 * M, 0.6 * M, (226, 222, 212), None)
        p.gable(top, 0.35 * M, shade(HEN_ROOF, 0.9), (226, 222, 212))
    vx, vy = g.at(long * 0.5, deep / 2, high + rise + 0.75)
    _bar(p, (vx, vy), (vx, vy - 1.1 * M), 0.06 * M, (80, 76, 70))
    p.blob(vx - 0.3 * M, vy - 1.75 * M, vx + 0.3 * M, vy - 1.15 * M, GOLD)
    p.polygon(
        [
            (vx - 0.25 * M, vy - 1.5 * M),
            (vx - 0.75 * M, vy - 2.05 * M),
            (vx - 0.15 * M, vy - 1.25 * M),
        ],
        GOLD,
    )
    _fleck(p, vx + 0.2 * M, vy - 1.85 * M, COMB, 0.12)


def _boarding_lines(p: Painter, face: Face, width: float, z0: float, z1: float) -> None:
    """The lapped edges of weatherboards along a wall from `z0` up to `z1`."""
    z = z0 + 0.28
    while z < z1 - 0.1:
        _rod(p, face, (0, z), (width, z), 0.05, shade(HOUSE_WHITE, 0.8))
        z += 0.28


def _coop(p: Painter, f: Frame, u: float, v: float, roof: RGB) -> None:
    """A movable coop 2.6 by 1.8 m on four iron wheels: a boarded hut on a frame with a
    pop-hole and a ramp, and a pitched roof of felt."""
    long, deep, high, lift = 2.6, 1.8, 1.1, 0.45
    g = Frame(*f.at(u, v))
    _cast(p, g, (0, long, 0, deep), high + lift + 0.6)
    for s, t in ((0.3, 0.1), (long - 0.3, 0.1), (long - 0.1, deep - 0.3)):
        x, y = g.at(s, t, 0.25)
        p.ellipse(x - 0.28 * M, y - 0.28 * M, x + 0.28 * M, y + 0.28 * M, (52, 50, 50))
    lit, side = _hall(p, g, (0, long, 0, deep), lift, lift + high, (196, 168, 120))
    for face, width in ((lit, long), (side, deep)):
        z = lift + 0.25
        while z < lift + high - 0.05:
            _rod(p, face, (0, z), (width, z), 0.04, (150, 124, 86))
            z += 0.25
    _pane(p, lit, 1.0, 1.4, lift + 0.05, lift + 0.5, (44, 36, 32))
    x0, y0 = lit.at(1.0, lift)
    x1, y1 = lit.at(1.4, lift)
    p.polygon([(x0, y0), (x1, y1), g.at(1.4, -1.1), g.at(1.0, -1.1)], (176, 140, 96))
    top = (
        g.at(0, 0, lift + high),
        g.at(long, 0, lift + high),
        g.at(long, deep, lift + high),
        g.at(0, deep, lift + high),
    )
    p.gable(top, 0.9 * M, roof, (196, 168, 120))


def _perch(p: Painter, f: Frame, u: float, v: float) -> None:
    """A perch of three peeled poles 3.2 m long laid across two A-frames, the highest 1.2 m up,
    drawn stout so it shows among the hens (BEAST)."""
    wood = (204, 176, 128)
    x, y = f.at(u + 1.6, v)
    w = 2.0 * math.sqrt(2) * M
    _oval_glaze(p, x - w, y - w * 0.3, x + w * 1.2, y + w * 0.4, CAST, 0.25)
    for s in (0.0, 3.2):
        for side in (-0.7, 0.7):
            _bar(p, f.at(u + s, v + side), f.at(u + s, v, 1.3), 0.18 * M, shade(wood, 0.72))
    for side, z in ((0.35, 0.65), (0.0, 1.2), (-0.35, 0.65)):
        _bar(
            p,
            f.at(u - 0.2, v + side, z - 0.05),
            f.at(u + 3.4, v + side, z - 0.05),
            0.12 * M,
            shade(wood, 0.6),
        )
        _bar(p, f.at(u - 0.2, v + side, z), f.at(u + 3.4, v + side, z), 0.16 * M, wood)


def _shelter(p: Painter, f: Frame, u: float, v: float) -> None:
    """A shade shelter: a sheet of green-painted iron 3.5 by 3 m on four posts, sloping back."""
    g = Frame(*f.at(u, v))
    a = g.at
    x, y = a(1.75, 1.5)
    w = 2.6 * math.sqrt(2) * M
    _oval_glaze(p, x - w * 0.9, y - w * 0.4, x + w * 1.2, y + w * 0.5, CAST, 0.3)
    for s, t, z in ((0, 3, 1.5), (3.5, 3, 1.5)):
        _bar(p, a(s, t), a(s, t, z), 0.12 * M, POST)
    roof = (84, 116, 82)
    p.polygon([a(0, 0, 1.15), a(3.5, 0, 1.15), a(3.5, 3, 1.55), a(0, 3, 1.55)], roof)
    p.polygon([a(0, 0, 1.15), a(3.5, 0, 1.15), a(3.5, 0, 1.05), a(0, 0, 1.05)], shade(roof, 0.7))
    for k in range(1, 7):
        s = 3.5 * k / 7
        _bar(p, a(s, 0.05, 1.16), a(s, 2.95, 1.54), 0.04 * M, shade(roof, 1.18))
    for s, t, z in ((0, 0, 1.15), (3.5, 0, 1.15)):
        _bar(p, a(s, t), a(s, t, z), 0.12 * M, POST)


def _tube_feeder(p: Painter, f: Frame, u: float, v: float) -> None:
    """A tube feeder 0.7 m tall: a galvanised tube of grain under a red lid, standing in its red
    pan, drawn half as big again so it shows among the hens (BEAST)."""
    k = 1.5
    x, y = f.at(u, v)
    w = 0.2 * k * math.sqrt(2) * M
    red = (190, 50, 42)
    _oval_glaze(p, x - w * 2.2, y - w * 0.7, x + w * 2.8, y + w, CAST, 0.3)
    _turned(
        p,
        x,
        y,
        [(0, w * 1.9), (0.1 * k * M, w * 2.2), (0.16 * k * M, w * 2.2)],
        red,
        (210, 182, 112),
    )
    _turned(p, x, y - 0.12 * k * M, [(0, w), (0.5 * k * M, w)], GALVANISED)
    _turned(
        p, x, y - 0.62 * k * M, [(0, w * 1.25), (0.14 * k * M, w * 0.4), (0.18 * k * M, 0)], red
    )


def _drinker(p: Painter, f: Frame, u: float, v: float) -> None:
    """A red plastic bell drinker on the ground, water in its rim."""
    x, y = f.at(u, v)
    w = 0.4 * math.sqrt(2) * M
    _oval_glaze(p, x - w * 1.4, y - w * 0.5, x + w * 1.8, y + w * 0.7, CAST, 0.3)
    _turned(
        p,
        x,
        y,
        [
            (0, w * 1.3),
            (0.15 * M, w * 1.3),
            (0.2 * M, w * 0.9),
            (0.75 * M, w * 0.35),
            (0.85 * M, 0.1 * M),
        ],
        (196, 52, 44),
    )
    p.line(_arc(x, y, w * 1.15, 0.16 * M), (120, 150, 170))


def _feed_store(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """The feed store 4.5 by 4 m: a shed of tarred boards with a double door, under a red roof,
    sacks of feed stacked by it."""
    long, deep, high, rise = 4.5, 4.0, 2.6, 1.4
    g = Frame(*f.at(u, v))
    _cast(p, g, (0, long, 0, deep), high + rise * 0.6)
    tar = (74, 66, 60)
    lit, side = _hall(p, g, (0, long, 0, deep), 0, high, tar)
    for face, width in ((lit, long), (side, deep)):
        s = 0.25
        while s < width - 0.1:
            _rod(p, face, (s, 0), (s, high - 0.05), 0.05, shade(tar, 0.7))
            s += 0.35
    _pane(p, lit, 1.4, 3.1, 0, 2.1, shade(tar, 1.35))
    _rod(p, lit, (2.25, 0), (2.25, 2.1), 0.05, shade(tar, 0.6))
    _gable_roof(
        p,
        g,
        long,
        deep,
        high,
        rise,
        HEN_ROOF,
        "seam",
        tar,
        rng,
        eave=0.3,
        verge=0.25,
        board=HOUSE_WHITE,
    )
    for k, (du, dv) in enumerate(((1.0, -0.8), (1.8, -0.9), (1.4, -0.7))):
        x, y = g.at(du, dv, 0.0 if k < 2 else 0.6)
        p.ellipse(x - 0.45 * M, y - 0.65 * M, x + 0.45 * M, y, (220, 208, 176))
        p.line([(x - 0.3 * M, y - 0.5 * M), (x + 0.3 * M, y - 0.5 * M)], (150, 136, 110))


# Mink's buildings ------------------------------------------------------------------------------


def _cold_store(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """The cold store 4 by 3.5 m where the fish and offal are kept: a white box of insulated
    panels with a heavy door and its humming cooler on the gable."""
    long, deep, high = 4.0, 3.5, 2.8
    g = Frame(*f.at(u, v))
    _cast(p, g, (0, long, 0, deep), high)
    panel = (226, 228, 226)
    lit, side = _hall(p, g, (0, long, 0, deep), 0, high, panel, shade(panel, 0.92))
    for face, width in ((lit, long), (side, deep)):
        s = 1.0
        while s < width - 0.2:
            _rod(p, face, (s, 0.05), (s, high - 0.05), 0.04, shade(panel, 0.8))
            s += 1.0
    _pane(p, lit, 1.4, 2.6, 0, 2.2, shade(panel, 0.9))
    _rod(p, lit, (2.45, 1.0), (2.45, 1.3), 0.12, (70, 70, 74))
    _pane(p, side, 0.9, 2.6, 1.4, 2.3, (120, 126, 130), 0.15)
    for k in range(4):
        _rod(p, side, (1.0, 1.5 + 0.2 * k), (2.5, 1.5 + 0.2 * k), 0.04, (80, 84, 88), 0.16)


# The holdings -----------------------------------------------------------------------------------


def _segments(
    outline: list[tuple[float, float]],
) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    return list(zip(outline, outline[1:] + outline[:1], strict=True))


def _along(a: tuple[float, float], b: tuple[float, float], t: float) -> tuple[float, float]:
    """The ground point `t` metres along from `a` towards `b`."""
    long = math.hypot(b[0] - a[0], b[1] - a[1])
    return a[0] + (b[0] - a[0]) * t / long, a[1] + (b[1] - a[1]) * t / long


def _outside(a: tuple[float, float], b: tuple[float, float], inside: tuple[float, float]) -> float:
    """1 if the left of the stretch from `a` to `b` is outside a holding whose middle is
    `inside`, else -1."""
    nu, nv = -(b[1] - a[1]), b[0] - a[0]
    mu, mv = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    return -1.0 if (inside[0] - mu) * nu + (inside[1] - mv) * nv > 0 else 1.0


def _edge_tufts(
    p: Painter,
    f: Frame,
    a: tuple[float, float],
    b: tuple[float, float],
    offset: float,
    rng: random.Random,
    every: float = 2.2,
    skip: tuple[tuple[float, float], ...] = (),
    flowers: tuple[RGB, ...] = (),
) -> None:
    """Rank grass left standing along a fence from `a` to `b`, `offset` metres to its left."""
    long = math.hypot(b[0] - a[0], b[1] - a[1])
    nu, nv = -(b[1] - a[1]) / long, (b[0] - a[0]) / long
    t = rng.uniform(0.2, every)
    spots = []
    while t < long - 0.3:
        if not any(s0 < t < s1 for s0, s1 in skip):
            u, v = _along(a, b, t)
            o = offset * rng.uniform(0.6, 1.3)
            spots.append((u + nu * o, v + nv * o))
        t += every * rng.uniform(0.5, 1.4)
    for u, v in sorted(spots, key=lambda s: s[0] - s[1]):
        flower = rng.choice(flowers) if flowers and rng.random() < 0.3 else None
        _tussock(p, *f.at(u, v), rng.uniform(0.5, 0.9), rng, flower)


def _heading(frm: tuple[float, float], to: tuple[float, float]) -> float:
    """Which way on the sprite (Pose) a beast at ground point `frm` heads to look at `to`, kept
    to the sides the map shows it best from."""
    du, dv = to[0] - frm[0], to[1] - frm[1]
    h = math.atan2((du - dv) / math.sqrt(2), (du + dv) / math.sqrt(2))
    if abs(h) <= math.pi / 2:
        return max(-0.6, min(0.6, h))
    base = math.pi if h > 0 else -math.pi
    return base + max(-0.6, min(0.6, h - base))


THISTLE: RGB = (176, 112, 176)
BUTTERCUP: RGB = (240, 206, 64)
HAWTHORN: RGB = (240, 236, 222)

# The sides of a holding's hexagon (_herd_hex) in the order of its corners: the front right,
# right, back right, back left, left and front left stretches. Those along the left and right of
# the cell show side on, their hedges kept close in so the holding stays inside its cell.
FRONT_RIGHT, RIGHT, BACK_RIGHT, BACK_LEFT, LEFT, FRONT_LEFT = range(6)
SIDE_ON = (RIGHT, LEFT)


def _herd_gap_at(a: Spot, b: Spot, u: float) -> float:
    """How far along the stretch from `a` to `b` it reaches the ground line `u`."""
    long = math.hypot(b[0] - a[0], b[1] - a[1])
    return (u - a[0]) / (b[0] - a[0]) * long


def _herd_step(at: Spot, inward: Spot, k: float, side: float = 0.0) -> Spot:
    """The ground point `k` metres in from `at` along `inward` and `side` metres to its left."""
    return at[0] + inward[0] * k - inward[1] * side, at[1] + inward[1] * k + inward[0] * side


def _herd_hedges(
    p: Painter,
    f: Frame,
    segments: list[tuple[Spot, Spot]],
    sides: tuple[int, ...],
    inside: Spot,
    rng: random.Random,
    gaps: dict[int, tuple[tuple[float, float], ...]],
    out: float,
    every: float,
    blossom: RGB | None = None,
) -> None:
    """The hedgerow outside each of `sides` of a holding, `out` metres out from its fence (closer
    along the sides that show side on), left open at `gaps` and at the corners."""
    for i in sides:
        a, b = segments[i]
        long = math.hypot(b[0] - a[0], b[1] - a[1])
        reach = 0.9 if i in SIDE_ON else out
        holes = ((-1.0, 2.2), (long - 2.2, long + 1.0), *gaps.get(i, ()))
        _hedgerow(p, f, a, b, reach * _outside(a, b, inside), rng, holes, every, blossom)


def cattle_ranch() -> Sprite:
    """A cattle farm sitting in the green countryside: a pasture of the land's own grass filling
    its cell, closed by a white post-and-rail fence that runs round the cell level with the roads
    along its edges, with bushes, rank grass and a few trees of the hedgerow along the outside of
    it; the grass trodden to earth only where the herd gathers, at the gates, round a ring feeder
    and a trough, and along the path from the field gate, which runs on out through the gate
    into the land beyond. At its back, behind a second fence and gate, the farmyard: a weathered
    red boarded barn 20 by 11 m with a cupola and gravel before its doors, a tower silo, a Dutch
    barn full of hay, round bales and a muck heap, a cart track running out of its gate. Over the
    pasture a herd of piebald black-and-white cows, some red-and-white, a few plain red or black,
    with their calves, grazing, standing about and lying out in twos and threes, drawn twice
    their size (BEAST)."""
    rng = random.Random(7)
    land = random.Random(17)
    p = Painter(80, 76, (40, 48))
    f = _holding(41.0, 41.0)
    inside = (20.5, 20.5)
    ring = _herd_hex(inside)
    segments = _segments(ring)
    cross = (
        _herd_meet((20.0, 26.4), (0.0, 27.2), ring),
        _herd_meet((20.0, 26.4), (40.0, 25.6), ring),
    )
    main_gate, yard_gate = (5.0, 8.6), (4.8, 8.3)
    field_gate = (_herd_gap_at(*cross, 9.6), _herd_gap_at(*cross, 13.2))
    feeder, trough = (21.5, 12.8), (13.6, 22.6)
    gate_mid = _along(*segments[FRONT_LEFT], sum(main_gate) / 2)
    yard_mid = _along(*segments[BACK_LEFT], sum(yard_gate) / 2)
    field_mid = _along(*cross, sum(field_gate) / 2)
    gin = _herd_inward(*segments[FRONT_LEFT], inside)
    yin = _herd_inward(*segments[BACK_LEFT], inside)
    step = _herd_step
    _herd_lay(
        p,
        f,
        _herd_track(
            [
                step(gate_mid, gin, 0.5),
                step(gate_mid, gin, -3.0, 0.4),
                step(gate_mid, gin, -6.0, 1.4),
            ],
            1.4,
            land,
            4.0,
        ),
        "earth",
        3,
        0.7,
    )
    ruts = []
    for off in (-0.55, 0.55):
        ruts += _herd_track(
            [
                step(yard_mid, yin, 0.0, off),
                step(yard_mid, yin, -3.0, off + 0.3),
                step(yard_mid, yin, -6.0, off + 1.0),
            ],
            0.7,
            land,
            3.0,
        )
        ruts += _herd_track(
            [
                step(yard_mid, yin, 0.0, off),
                step(yard_mid, yin, 2.5, off),
                (3.5, 30.2 + off),
                (7.0, 28.6 + off * 0.6),
                (10.6, 28.2),
            ],
            0.7,
            land,
        )
    _herd_lay(p, f, ruts, "earth", 3, 0.7)
    _herd_lay(
        p,
        f,
        _herd_rough(
            [
                (10.7, 28.2, 2.4),
                (20.3, 28.2, 2.4),
                (27.6, 28.0, 2.0),
                (*step(yard_mid, yin, 1.6), 1.8),
                (*step(gate_mid, gin, 1.4, 0.3), 2.0),
                (field_mid[0], field_mid[1] - 1.0, 2.2),
                (field_mid[0], field_mid[1] + 1.0, 1.6),
            ],
            land,
            5,
        ),
        "earth",
        3,
        0.7,
    )
    _herd_lay(p, f, _herd_rough([(10.7, 28.9, 1.6), (20.3, 28.9, 1.6)], land, 3), "gravel", 4, 0.85)
    _herd_lay(
        p,
        f,
        _herd_track(
            [
                step(gate_mid, gin, 1.0),
                (13.0, -1.5),
                (8.6, 6.0),
                (10.2, 13.0),
                (11.2, 20.0),
                (field_mid[0], field_mid[1] - 0.8),
            ],
            1.0,
            land,
        )
        + _herd_track([(10.2, 13.0), (15.5, 13.6), (feeder[0] - 2.5, feeder[1])], 0.8, land),
        "earth",
        3,
        0.5,
    )
    _herd_lay(
        p,
        f,
        _herd_rough([(*feeder, 3.0), (trough[0] + 2.0, trough[1] - 0.6, 2.4)], land, 6),
        "earth",
        3,
        0.7,
    )
    _herd_lay(
        p,
        f,
        _herd_rough([(*feeder, 2.0), (trough[0] + 1.6, trough[1] - 0.8, 1.5)], land, 5),
        "mud",
        5,
        0.75,
    )
    inner = _segments(_herd_hex(inside, HERD_HEX - 1.6))
    _herd_lay(
        p,
        f,
        _herd_track(
            [
                _along(*inner[FRONT_LEFT], 11.0),
                inner[FRONT_LEFT][1],
                _along(*inner[FRONT_RIGHT], 22.0),
            ],
            0.6,
            land,
            4.0,
        ),
        "earth",
        3,
        0.3,
    )
    _pats_scattered(p, f, (3, 38, 3, 24), 12, rng)
    _tree(p, *f.at(-2.2, 41.8), 2)
    _tree(p, *f.at(23.0, 44.6), 0)
    back = (RIGHT, BACK_RIGHT, BACK_LEFT, LEFT)
    yard_way = (yard_gate[0] - 1.5, yard_gate[1] + 1.5)
    _herd_hedges(p, f, segments, back, inside, land, {BACK_LEFT: (yard_way,)}, 1.9, 2.4, HAWTHORN)
    for i in back:
        a, b = segments[i]
        if i == BACK_LEFT:
            _white_rails(p, f, a, b, land, (yard_gate,))
            _white_gate(p, f, _along(a, b, yard_gate[0]), _along(a, b, yard_gate[1]), 0.0)
        else:
            _white_rails(p, f, a, b, land)
    for i, (a, b) in enumerate(segments):
        _edge_tufts(
            p,
            f,
            a,
            b,
            -0.8 * _outside(a, b, inside),
            land,
            2.6,
            ((main_gate[0] - 1, main_gate[1] + 1),) if i == FRONT_LEFT else (),
            (THISTLE, BUTTERCUP),
        )
    _edge_tufts(
        p,
        f,
        cross[0],
        cross[1],
        0.8,
        land,
        2.6,
        ((field_gate[0] - 1, field_gate[1] + 1),),
        (THISTLE,),
    )
    _red_barn(p, f, 5.5, 29.5, rng)
    _silo(p, f, 28.4, 37.6, 2.3, 12.5)
    _hay_barn(p, f, 30.2, 29.6, rng)
    _muck_heap(p, f, 27.0, 28.4, rng)
    for k, bu in enumerate((33.4, 35.2, 37.0)):
        _round_bale(p, f, bu, 27.0 + 0.15 * k)
    _white_rails(p, f, cross[0], cross[1], land, (field_gate,))
    _white_gate(p, f, _along(*cross, field_gate[0]), _along(*cross, field_gate[1]), 1.1)
    herd = [
        (19.0, 13.8, HOLSTEIN, "graze", feeder, 1.0),
        (24.4, 11.2, RED_PIED, "graze", feeder, 1.0),
        (22.6, 16.0, HOLSTEIN, "stand", feeder, 1.0),
        (17.0, 21.6, HOLSTEIN, "graze", (15.0, 23.2), 1.0),
        (12.2, 21.0, ANGUS, "stand", (14.6, 23.2), 1.0),
        (4.2, 16.4, HOLSTEIN, "lie", (0.0, 18.0), 1.0),
        (7.0, 19.6, HEREFORD, "lie", (12.0, 22.0), 1.0),
        (3.8, 22.6, HOLSTEIN, "lie", (9.0, 23.0), 1.0),
        (8.6, 7.6, HOLSTEIN, "graze", (3.0, 6.0), 1.0),
        (14.6, 3.8, RED_PIED, "graze", (20.0, 6.0), 1.0),
        (27.0, 4.6, HOLSTEIN, "graze", (22.0, 3.0), 1.0),
        (33.0, 9.4, SIMMENTAL, "stand", (40.0, 12.0), 1.0),
        (37.0, 16.4, HOLSTEIN, "graze", (33.0, 13.0), 1.0),
        (30.4, 19.6, RED_POLL, "graze", (35.0, 22.0), 1.0),
        (35.6, 22.6, HOLSTEIN, "lie", (30.0, 22.0), 1.0),
        (26.2, 21.0, RED_PIED, "stand", (22.0, 20.0), 1.0),
        (5.6, 18.4, HOLSTEIN, "lie", (9.0, 20.0), 0.62),
        (34.6, 11.4, SIMMENTAL, "stand", (31.0, 10.0), 0.62),
        (28.6, 6.4, HOLSTEIN, "graze", (33.0, 7.0), 0.62),
    ]
    things: list[tuple[float, tuple]] = [
        (cu - cv, ("cow", cow)) for cow in herd for cu, cv in [cow[:2]]
    ]
    things.append((feeder[0] - feeder[1], ("feeder",)))
    things.append((trough[0] + 4 - trough[1], ("trough",)))
    for _, item in sorted(things, key=lambda t: t[0]):
        if item[0] == "feeder":
            _ring_feeder(p, f, *feeder, rng)
        elif item[0] == "trough":
            _water_trough(p, f, *trough)
        else:
            cu, cv, coat, pose, look, size = item[1]
            cow(p, *f.at(cu, cv), coat, _heading((cu, cv), look), pose, rng, size * BEAST)
    a, b = segments[FRONT_RIGHT]
    _white_rails(p, f, a, b, land)
    a, b = segments[FRONT_LEFT]
    _white_rails(p, f, a, b, land, (main_gate,))
    _white_gate(p, f, _along(a, b, main_gate[0]), _along(a, b, main_gate[1]), 0.0)
    way = (main_gate[0] - 2.0, main_gate[1] + 2.0)
    _herd_hedges(
        p, f, segments, (FRONT_RIGHT, FRONT_LEFT), inside, land, {FRONT_LEFT: (way,)}, 1.6, 3.4
    )
    return p.sprite()


def _pats_scattered(p: Painter, f: Frame, ground: Ground, count: int, rng: random.Random) -> None:
    """Cow pats dropped here and there over the grass."""
    u0, u1, v0, v1 = ground
    for _ in range(count):
        x, y = f.at(rng.uniform(u0, u1), rng.uniform(v0, v1))
        r = rng.uniform(0.2, 0.3) * M
        p.blob(x - r, y - r * 0.5, x + r, y + r * 0.5, (96, 90, 60), 190)
        p.blob(x - r * 0.6, y - r * 0.4, x + r * 0.3, y, (118, 110, 74), 180)


def _rooted(
    p: Painter,
    f: Frame,
    ground: Ground,
    rng: random.Random,
    gathered: list[tuple[float, float, float]],
) -> None:
    """A paddock the pigs have rooted up: ragged mud where they gather, wettest at its heart,
    clods turned over in it, and the grass still green in between and along the fences."""
    u0, u1, v0, v1 = ground
    spots = list(gathered)
    for _ in range(3):
        spots.append(
            (
                rng.uniform(u0 + 2.5, u1 - 2.5),
                rng.uniform(v0 + 2.5, v1 - 2.5),
                rng.uniform(2.0, 3.2),
            )
        )
    _herd_lay(p, f, _herd_rough(spots, rng, 8), "mud", 5, 0.72)
    _herd_lay(p, f, _herd_rough([(u, v, r * 0.6) for u, v, r in gathered], rng, 5), "mud", 9, 0.55)
    for u, v, r in spots:
        for _ in range(int(r * 5)):
            a, d = rng.uniform(0, 2 * math.pi), rng.uniform(0, 0.8) * r
            x, y = f.at(u + d * math.cos(a), v + d * math.sin(a))
            rr = rng.uniform(0.14, 0.28) * M
            p.blob(
                x - rr * 1.4,
                y - rr * 0.5,
                x + rr * 1.4,
                y + rr * 0.5,
                shade(MUD, rng.choice((0.74, 0.82, 1.2, 1.3))),
                170,
            )


def pig_farm() -> Sprite:
    """A pig farm sitting in the green countryside: a holding filling its cell inside a white
    rail fence that runs round the cell level with the roads along its edges, bushes and rank
    grass of the hedgerow along the outside of it and a tree in a paddock; the long pink sty
    with its gable to the front down one side, a walled concrete run before each pen along it,
    a stack of straw under a tarpaulin, a feed bin and a muck heap by its gable, and a cart track
    out through the gate; the rest six paddocks either side of a trodden drove, parted by
    electric fences, each rooted to ragged mud round a tin ark with straw spilling from its door,
    a wallow and a feeder, the grass still green between, the drove running on out through its
    gate; pink, ginger, spotted and saddleback pigs and piglets rooting, standing about and
    lying in the wallows, drawn twice their size (BEAST)."""
    rng = random.Random(5)
    land = random.Random(15)
    long, deep = 44.0, 38.0
    p = Painter(80, 72, (40, 46))
    f = _holding(long, deep)
    inside = (22.0, 19.0)
    ring = _herd_hex(inside)
    segments = _segments(ring)
    sty_u, sty_v, sty_long, reach = 1.0, 14.0, 23.0, 3.2
    paddocks_u, drove = 12.5, (17.0, 20.5)
    cols = [paddocks_u + (long - paddocks_u) * k / 3 for k in range(4)]
    rows = [(drove[1], deep - 0.6), (0.4, drove[0])]
    drove_ends = [_herd_meet((paddocks_u, v), (long, v), ring) for v in drove]
    drove_side = segments[FRONT_RIGHT]
    drove_gate = (
        math.dist(drove_side[0], drove_ends[0]) + 0.3,
        math.dist(drove_side[0], drove_ends[1]) - 0.3,
    )
    yard_gate = (16.0, 19.6)
    yard_mid = _along(*segments[LEFT], sum(yard_gate) / 2)
    drove_mid = _along(*drove_side, sum(drove_gate) / 2)
    yin = _herd_inward(*segments[LEFT], inside)
    din = _herd_inward(*drove_side, inside)
    step = _herd_step
    ruts = []
    for off in (-0.5, 0.5):
        ruts += _herd_track(
            [
                step(yard_mid, yin, 0.0, off),
                step(yard_mid, yin, -1.4, off - 0.5),
                step(yard_mid, yin, -2.4, off - 1.8),
            ],
            0.7,
            land,
            2.0,
        )
        ruts += _herd_track(
            [step(yard_mid, yin, 0.0, off), step(yard_mid, yin, 3.0, off), (6.5, 4.5 + off)],
            0.7,
            land,
        )
    _herd_lay(p, f, ruts, "earth", 3, 0.7)
    _herd_lay(
        p,
        f,
        _herd_track(
            [
                step(drove_mid, din, 0.0),
                step(drove_mid, din, -3.0, 0.3),
                step(drove_mid, din, -6.0),
            ],
            1.8,
            land,
            4.0,
        ),
        "earth",
        3,
        0.6,
    )
    _herd_lay(
        p,
        f,
        _herd_rough(
            [
                (4.0, 12.6, 2.0),
                (8.2, 12.0, 1.9),
                (10.4, 9.0, 1.8),
                (6.5, 4.5, 2.0),
                (*step(yard_mid, yin, 1.5), 1.8),
                (10.5, 15.5, 1.5),
            ],
            land,
            5,
        ),
        "earth",
        3,
        0.7,
    )
    _herd_lay(
        p,
        f,
        _herd_track([(paddocks_u - 1.0, 18.75), step(drove_mid, din, 1.0)], 2.6, land),
        "earth",
        3,
        0.5,
    )
    _herd_lay(
        p,
        f,
        _herd_track([(paddocks_u - 2.0, 18.2), (drove_mid[0] - 1.0, 18.2)], 0.45, land)
        + _herd_track([(paddocks_u - 2.0, 19.4), (drove_mid[0] - 1.0, 19.4)], 0.45, land),
        "mud",
        5,
        0.5,
    )
    layout = {}
    for r, (v0, v1) in enumerate(rows):
        for c, (u0, u1) in enumerate(pairwise(cols)):
            ark = (u0 + 0.9 + rng.uniform(0, 1.2), v1 - 3.6 - rng.uniform(0, 1.0))
            wallow = (
                u0 + (u1 - u0) * rng.uniform(0.5, 0.68),
                v0 + (v1 - v0) * rng.uniform(0.38, 0.55),
            )
            feeder = (
                u0 + (u1 - u0) * rng.uniform(0.2, 0.32),
                v0 + (v1 - v0) * 0.15 + 1.0 if r else v0 + 2.0,
            )
            layout[(r, c)] = (ark, wallow, feeder)
            near_drove = (u0 + (u1 - u0) * 0.5, v0 + 1.5 if r == 0 else v1 - 1.5, 2.6)
            _rooted(
                p,
                f,
                (u0, u1, v0, v1),
                rng,
                [(ark[0] + 4.0, ark[1] + 1.2, 3.0), (*wallow, 3.4), (*feeder, 2.4), near_drove],
            )
    _tree(p, *f.at(24.0, 41.6), 0)
    back = (RIGHT, BACK_RIGHT, BACK_LEFT, LEFT)
    rails = (0.3, 0.62, 0.95)
    yard_way = (yard_gate[0] - 2.0, yard_gate[1] + 2.0)
    _herd_hedges(p, f, segments, back, inside, land, {LEFT: (yard_way,)}, 1.9, 2.5, HAWTHORN)
    for i in back:
        a, b = segments[i]
        if i == LEFT:
            _white_rails(p, f, a, b, land, (yard_gate,), rails)
            _white_gate(p, f, _along(a, b, yard_gate[0]), _along(a, b, yard_gate[1]), 0.0)
        else:
            _white_rails(p, f, a, b, land, rails=rails)
    for i, (a, b) in enumerate(segments):
        skip = (
            ((yard_gate[0] - 1, yard_gate[1] + 1),)
            if i == LEFT
            else ((drove_gate[0] - 1, drove_gate[1] + 1),)
            if i == FRONT_RIGHT
            else ()
        )
        _edge_tufts(p, f, a, b, -0.8 * _outside(a, b, inside), land, 2.8, skip, (THISTLE,))
    _sty(p, f, sty_u, sty_v, sty_long, rng)
    g = Frame(*f.at(sty_u + 7.0, sty_v))
    a_ = g.at
    _floored(p, [a_(0, 0), a_(reach, 0), a_(reach, sty_long), a_(0, sty_long)], "concrete", 6)
    for _ in range(40):
        x, y = g.at(rng.uniform(0.2, reach - 0.2), rng.uniform(0.2, sty_long - 0.2))
        _fleck(p, x, y, shade(STRAW, rng.uniform(0.7, 1.0)), 0.12)
    pens = round(sty_long / 3.4)
    runs = [sty_long * (k + 0.5) / pens for k in range(pens)]
    edges = [0.0] + [(r0 + r1) / 2 for r0, r1 in pairwise(runs)] + [sty_long]
    brick = (172, 104, 80)
    pen_pigs = [
        (9.7, 15.8, LARGE_WHITE, "stand", 0.3, 1.0),
        (9.8, 26.0, OLD_SPOT, "root", math.pi - 0.3, 1.0),
        (9.9, 29.6, LARGE_WHITE, "lie", 0.2, 1.0),
        (9.5, 33.2, TAMWORTH, "stand", math.pi + 0.3, 1.0),
    ]
    things: list[tuple[float, tuple]] = [
        (sty_u + 7.0 + reach - sty_v - e, ("wall", e)) for e in edges
    ]
    things += [(pu - pv, ("pig", pig_)) for pig_ in pen_pigs for pu, pv in [pig_[:2]]]
    for _, item in sorted(things, key=lambda t: t[0]):
        if item[0] == "wall":
            gw = Frame(*f.at(sty_u + 7.0, sty_v + item[1] - 0.12))
            _hall(p, gw, (0, reach, 0, 0.24), 0, 0.95, brick, shade(brick, 1.18))
        else:
            pu, pv, hide, pose, heading, size = item[1]
            pig(p, *f.at(pu, pv), hide, heading, pose, rng, BEAST * size)
    gr = Frame(*f.at(sty_u + 7.0 + reach, sty_v))
    _hall(p, gr, (0, 0.24, 0, sty_long), 0, 0.95, brick, shade(brick, 1.18))
    _feed_bin(p, f, 6.5, 11.0, 7.0)
    _straw_stack(p, f, 1.6, 6.0, 5.5, 3.3, 2.7)
    _muck_heap(p, f, 10.0, 4.4, rng)
    herd = {
        (0, 0): [
            (0.35, 0.45, LARGE_WHITE, "root", 0.4, 1.0),
            (0.74, 0.3, OLD_SPOT, "stand", math.pi + 0.2, 1.0),
        ],
        (0, 1): [
            (0.3, 0.3, SADDLEBACK, "root", 0.2, 1.0),
            (0.0, 0.0, SADDLEBACK, "lie", math.pi, 1.0),
            (0.78, 0.22, SADDLEBACK, "root", math.pi - 0.4, 1.0),
        ],
        (0, 2): [
            (0.4, 0.3, TAMWORTH, "root", 0.5, 1.0),
            (0.76, 0.62, TAMWORTH, "stand", math.pi + 0.3, 1.0),
            (0.0, 0.0, TAMWORTH, "lie", 0.3, 1.0),
        ],
        (1, 0): [
            (0.3, 0.6, LARGE_WHITE, "lie", 0.2, 1.0),
            (0.48, 0.68, LARGE_WHITE, "lie", 0.5, 0.55),
            (0.56, 0.54, LARGE_WHITE, "root", math.pi, 0.55),
            (0.42, 0.42, LARGE_WHITE, "stand", 0.3, 0.55),
            (0.75, 0.28, LARGE_WHITE, "root", math.pi - 0.3, 1.0),
        ],
        (1, 1): [
            (0.25, 0.4, OLD_SPOT, "root", 0.3, 1.0),
            (0.0, 0.0, OLD_SPOT, "lie", math.pi + 0.3, 1.0),
            (0.78, 0.25, OLD_SPOT, "root", 0.5, 1.0),
        ],
        (1, 2): [
            (0.35, 0.3, SADDLEBACK, "stand", 0.2, 1.0),
            (0.52, 0.62, SADDLEBACK, "root", math.pi, 0.55),
            (0.6, 0.7, SADDLEBACK, "root", 0.4, 0.55),
            (0.74, 0.36, SADDLEBACK, "root", math.pi - 0.2, 1.0),
        ],
    }
    _poly_fence(
        p,
        f,
        (sty_u + 7.0 + reach, sty_v + sty_long),
        _herd_meet(
            (sty_u + 7.0 + reach, sty_v + sty_long), (sty_u + 7.0 + reach, deep + 10.0), ring
        ),
    )
    for r, (v0, v1) in enumerate(rows):
        for c, (u0, u1) in enumerate(pairwise(cols)):
            (au, av), (wu, wv), (fu, fv) = layout[(r, c)]
            items: list[tuple[float, tuple]] = [
                (au + 3.2 - av, ("ark",)),
                (wu - wv - 2.0, ("wallow",)),
                (fu - fv, ("feeder",)),
            ]
            for a_s, b_s, hide, pose, heading, size in herd[(r, c)]:
                if a_s == 0.0 and b_s == 0.0:
                    pu, pv = wu + rng.uniform(-0.4, 0.4), wv + rng.uniform(-0.3, 0.3)
                else:
                    pu, pv = u0 + (u1 - u0) * a_s, v0 + (v1 - v0) * b_s
                items.append((pu - pv, ("pig", (pu, pv, hide, pose, heading, size))))
            for _, item in sorted(items, key=lambda t: t[0]):
                if item[0] == "ark":
                    _ark(p, f, au, av, rng)
                elif item[0] == "wallow":
                    _wallow(p, f, wu, wv, 1.9, rng)
                elif item[0] == "feeder":
                    _pig_feeder(p, f, fu, fv)
                else:
                    pu, pv, hide, pose, heading, size = item[1]
                    pig(p, *f.at(pu, pv), hide, heading, pose, rng, BEAST * size)
            if c < 2:
                if r == 0:
                    _poly_fence(p, f, (u1, v0), _herd_meet((u1, v0), (u1, v0 + 10.0), ring))
                else:
                    _poly_fence(p, f, _herd_meet((u1, v1), (u1, v1 - 10.0), ring), (u1, v1))
        if r == 0:
            _poly_fence(p, f, (paddocks_u, drove[1]), drove_ends[1])
            _poly_fence(p, f, (paddocks_u, drove[0]), drove_ends[0])
    _poly_fence(
        p, f, _herd_meet((paddocks_u, drove[0]), (paddocks_u, -10.0), ring), (paddocks_u, drove[0])
    )
    a, b = segments[FRONT_RIGHT]
    _white_rails(p, f, a, b, land, (drove_gate,), rails)
    _white_gate(p, f, _along(a, b, drove_gate[0]), _along(a, b, drove_gate[1]), -0.9)
    a, b = segments[FRONT_LEFT]
    _white_rails(p, f, a, b, land, rails=rails)
    way = (drove_gate[0] - 2.5, drove_gate[1] + 2.5)
    _herd_hedges(
        p, f, segments, (FRONT_RIGHT, FRONT_LEFT), inside, land, {FRONT_RIGHT: (way,)}, 1.6, 3.4
    )
    return p.sprite()


HEN_POST: RGB = (150, 132, 106)


def _netting(
    p: Painter,
    f: Frame,
    start: tuple[float, float],
    end: tuple[float, float],
    out: tuple[float, float],
    rng: random.Random,
    gaps: tuple[tuple[float, float], ...] = (),
) -> None:
    """A fox-proof fence from `start` to `end` (u, v): weathered posts 2 m tall about every 3 m
    with wire netting stretched between them, faint against the grass, over a board along its
    foot, and an outrigger leaning `out` (u, v) from each post's top with two electric strands."""
    (u0, v0), (u1, v1) = start, end
    long = math.hypot(u1 - u0, v1 - v0)
    tone = 1.0 if abs(u1 - u0) >= abs(v1 - v0) else SHADED
    ou, ov = out

    def at(t: float, z: float, o: float = 0) -> Point:
        return f.at(u0 + (u1 - u0) * t / long + ou * o, v0 + (v1 - v0) * t / long + ov * o, z)

    for a, b in _runs(long, gaps):
        p.glaze([at(a, 0), at(b, 0), at(b, 1.8), at(a, 1.8)], shade(MESH, tone), 0.13)
        for z in (0.9, 1.8):
            _bar(p, at(a, z), at(b, z), 0.04 * M, shade(MESH, 1.12 * tone))
        _bar(p, at(a, 0.12), at(b, 0.12), 0.2 * M, shade(HEN_POST, 0.9 * tone))
        count = max(1, round((b - a) / 3))
        for k in range(count + 1):
            t = a + (b - a) * (k + (rng.uniform(-0.1, 0.1) if 0 < k < count else 0)) / count
            _bar(p, at(t, 0), at(t, 2.0), 0.15 * M, shade(HEN_POST, tone * rng.uniform(0.9, 1.05)))
            _bar(p, at(t, 1.9), at(t, 2.12, 0.42), 0.07 * M, shade(STEEL, 1.4 * tone))
        for z, o in ((2.0, 0.3), (2.1, 0.4)):
            _bar(p, at(a, z, o), at(b, z, o), 0.03 * M, shade(WIRE, tone))


def _flock(
    centres: list[tuple[float, float, float, int, str]],
    rng: random.Random,
    free: Callable[[float, float], bool],
    gap: float = 1.25,
) -> list[tuple[float, float, Plumage, str, float]]:
    """Hens gathered round each of `centres` (u, v, reach, how many, what they do), none closer
    than `gap` metres to another, in the mix of colours a free range keeps."""
    mix = [
        RUSSET_HEN,
        RUSSET_HEN,
        WHITE_HEN,
        GOLDEN_HEN,
        RUSSET_HEN,
        WHITE_HEN,
        BLACK_HEN,
        SPECKLED_HEN,
        SUSSEX_HEN,
        WHITE_HEN,
        GOLDEN_HEN,
        RUSSET_HEN,
    ]
    birds: list[tuple[float, float, Plumage, str, float]] = []
    for cu, cv, reach, count, doing in centres:
        placed, tries = 0, 0
        while placed < count and tries < 60:
            tries += 1
            a, d = rng.uniform(0, 2 * math.pi), reach * math.sqrt(rng.uniform(0.05, 1))
            u, v = cu + d * math.cos(a), cv + d * math.sin(a)
            if not free(u, v) or any(math.hypot(u - bu, v - bv) < gap for bu, bv, *_ in birds):
                continue
            pose = doing if doing != "mixed" else rng.choice(("peck", "peck", "stand"))
            heading = (
                _heading((u, v), (cu, cv))
                if doing == "peck" and rng.random() < 0.6
                else rng.choice((rng.uniform(-0.6, 0.6), math.pi + rng.uniform(-0.6, 0.6)))
            )
            birds.append((u, v, rng.choice(mix), pose, heading))
            placed += 1
    return birds


def chicken_farm() -> Sprite:
    """A poultry farm sitting in the green countryside: a free range filling its cell inside a
    fox-proof fence of wire netting 2 m high that runs round the cell level with the roads along
    its edges, its posts weathered, an outrigger of electric strands leaning out along its top,
    bushes and rank grass of the hedgerow along the outside of it and a tree in the range; across the middle a long henhouse of
    white weatherboards raised on piers under a red roof, its pop-holes and ramps opening onto
    the range, a feed bin and a store by its gable; on the range, its grass pecked thin and
    scratched bare in ragged patches round the house, the coops, the feeders and the bushes left
    for cover, three movable coops on wheels, perches, a shade shelter, dust baths, feeders and
    drinkers; and flocks of white, russet, golden, black and speckled hens with their cockerels
    pecking, dust-bathing and perching, drawn four times their size (twice BEAST); a path runs
    out through the gate."""
    rng = random.Random(3)
    land = random.Random(13)
    long, deep = 40.0, 42.0
    p = Painter(80, 72, (40, 44))
    f = _holding(long, deep)
    inside = (20.0, 21.0)
    segments = _segments(_herd_hex(inside))
    house_u, house_v, house_long = 4.0, 23.0, 26.0
    gate = (5.0, 8.2)
    gate_mid = _along(*segments[FRONT_LEFT], sum(gate) / 2)
    gin = _herd_inward(*segments[FRONT_LEFT], inside)
    coops = [(6.6, 7.6, COOP_GREEN), (21.0, 12.0, (156, 76, 58)), (30.6, 4.4, COOP_GREEN)]
    feeders = [(13.0, 17.6), (28.6, 14.6), (11.6, 4.4), (35.2, 12.4), (16.0, 34.6)]
    drinkers = [(19.2, 18.8), (24.2, 7.4), (8.4, 14.6), (28.2, 35.2)]
    dust_baths = [(34.4, 20.4), (3.6, 18.6), (18.0, 3.4)]
    covers = [(36.4, 6.6, 1.6), (3.0, 30.6, 1.4), (33.6, 36.2, 1.5)]
    shelter = (25.6, 18.2)
    perches = [(2.4, 10.4), (15.4, 8.8)]
    _herd_lay(
        p,
        f,
        _herd_track(
            [
                _herd_step(gate_mid, gin, 0.3),
                _herd_step(gate_mid, gin, -2.5, -0.4),
                _herd_step(gate_mid, gin, -5.0, -1.2),
            ],
            1.2,
            land,
            3.5,
        ),
        "earth",
        3,
        0.6,
    )
    _herd_lay(
        p,
        f,
        _herd_rough(
            [
                (house_u + house_long * t, house_v - 2.4, 2.8)
                for t in (0.06, 0.22, 0.38, 0.54, 0.7, 0.86, 0.98)
            ]
            + [(house_u + house_long * t, house_v + 8.8, 2.0) for t in (0.15, 0.4, 0.65, 0.9)]
            + [(cu + 1.3, cv + 0.6, 2.6) for cu, cv, _ in coops]
            + [(u, v, 1.7) for u, v in feeders + drinkers]
            + [(u + 0.4, v - 0.6, r * 1.6) for u, v, r in covers]
            + [
                (shelter[0] + 1.7, shelter[1] + 1.4, 2.4),
                (*gate_mid, 1.6),
                (*_herd_step(gate_mid, gin, 2.0), 1.8),
            ],
            land,
        ),
        "earth",
        3,
        0.55,
    )
    _herd_lay(
        p,
        f,
        _herd_rough(
            [(u, v, 1.5) for u, v in dust_baths] + [(u + 1.0, v + 0.8, 1.1) for u, v in dust_baths],
            land,
            5,
        ),
        "sand",
        4,
        0.8,
        0.3,
    )
    back = (RIGHT, BACK_RIGHT, BACK_LEFT, LEFT)
    _tree(p, *f.at(19.5, 45.4), 2)

    def out_of(a: tuple[float, float], b: tuple[float, float]) -> tuple[float, float]:
        s = _outside(a, b, inside)
        long_ = math.hypot(b[0] - a[0], b[1] - a[1])
        return -(b[1] - a[1]) / long_ * s, (b[0] - a[0]) / long_ * s

    _herd_hedges(p, f, segments, back, inside, land, {}, 2.2, 2.5, HAWTHORN)
    for i in back:
        _netting(p, f, *segments[i], out_of(*segments[i]), land)
    for i, (a, b) in enumerate(segments):
        skip = ((gate[0] - 1, gate[1] + 1),) if i == FRONT_LEFT else ()
        _edge_tufts(p, f, a, b, -0.7 * _outside(a, b, inside), land, 2.6, skip, (BUTTERCUP,))
    blocked = [
        (house_u - 0.6, house_u + house_long + 0.6, house_v - 0.4, house_v + 7.0),
        (31.6, 39.4, 23.0, 32.0),
    ]
    blocked += [(cu - 0.4, cu + 3.0, cv - 0.8, cv + 2.1) for cu, cv, _ in coops]
    blocked += [(shelter[0] - 0.2, shelter[0] + 3.7, shelter[1] - 0.2, shelter[1] + 3.2)]
    blocked += [(u - r * 1.1, u + r * 1.1, v - r * 0.6, v + r * 1.4) for u, v, r in covers]
    blocked += [(pu - 0.3, pu + 3.5, pv - 0.9, pv + 0.9) for pu, pv in perches]
    blocked += [(u - 0.7, u + 0.7, v - 0.7, v + 0.7) for u, v in feeders + drinkers]

    def free(u: float, v: float) -> bool:
        if not (1.4 < u < long - 1.4 and 1.4 < v < deep - 1.4):
            return False
        return all(not (u0 < u < u1 and v0 < v < v1) for u0, u1, v0, v1 in blocked)

    centres = [
        (house_u + house_long * t, house_v - 2.0, 2.2, 3, "mixed")
        for t in (0.1, 0.3, 0.5, 0.7, 0.9)
    ]
    centres += [(u, v, 1.9, 4, "peck") for u, v in feeders[:4]]
    centres += [(u, v, 1.4, 2, "dust") for u, v in dust_baths[:2]] + [
        (u, v, 2.0, 2, "stand") for u, v in dust_baths[:2]
    ]
    centres += [
        (shelter[0] + 1.7, shelter[1] - 0.8, 2.0, 4, "mixed"),
        (feeders[4][0], feeders[4][1], 2.4, 4, "peck"),
    ]
    centres += [(cu + 1.3, cv - 1.4, 1.8, 2, "mixed") for cu, cv, _ in coops]
    centres += [(u + 0.2, v - r - 0.8, 1.6, 2, "mixed") for u, v, r in covers]
    centres += [(rng.uniform(4, 36), rng.uniform(3, 20), 2.5, 1, "mixed") for _ in range(5)]
    birds = _flock(centres, rng, free)
    cocks = [
        (11.2, 19.4, COCKEREL, "cock", 0.3),
        (29.6, 9.8, COCKEREL, "cock", math.pi - 0.2),
        (21.6, 33.0, COCKEREL, "cock", 0.5),
    ]
    things: list[tuple[float, tuple]] = [
        (u - v, ("hen", (u, v, pl, pose, h))) for u, v, pl, pose, h in birds + cocks
    ]
    for cu, cv, roof in coops:
        things.append((cu + 2.6 - cv, ("coop", cu, cv, roof)))
    for pu, pv in perches:
        things.append((pu + 2.8 - pv - 0.5, ("perch", pu, pv)))
    things.append((shelter[0] + 3.5 - shelter[1], ("shelter",)))
    for u, v in feeders:
        things.append((u - v, ("feeder", u, v)))
    for u, v in drinkers:
        things.append((u - v, ("drinker", u, v)))
    for u, v, r in covers:
        things.append((u - v, ("cover", u, v, r)))
    things.append((house_u + house_long - house_v, ("house",)))
    things.append((36.0 - 30.0, ("bin",)))
    things.append((33.0 + 4.5 - 24.5, ("store",)))
    perch_mix = [RUSSET_HEN, WHITE_HEN, BLACK_HEN, GOLDEN_HEN, RUSSET_HEN]
    for _, item in sorted(things, key=lambda t: t[0]):
        kind = item[0]
        if kind == "hen":
            u, v, pl, pose, h = item[1]
            hen(p, *f.at(u, v), pl, h, pose, rng)
        elif kind == "coop":
            _coop(p, f, item[1], item[2], item[3])
        elif kind == "perch":
            _perch(p, f, item[1], item[2])
            for n, (t, side, z) in enumerate(
                (
                    (0.6, 0.0, 1.2),
                    (1.7, 0.0, 1.2),
                    (2.8, 0.0, 1.2),
                    (1.1, -0.35, 0.65),
                    (2.3, -0.35, 0.65),
                )
            ):
                x, y = f.at(item[1] + t, item[2] + side, z)
                hen(p, x, y + 0.04 * M, perch_mix[n], 0.0 if n % 2 else math.pi, "stand", rng)
        elif kind == "shelter":
            _shelter(p, f, *shelter)
        elif kind == "feeder":
            _tube_feeder(p, f, item[1], item[2])
        elif kind == "drinker":
            _drinker(p, f, item[1], item[2])
        elif kind == "cover":
            _bush(p, *f.at(item[1], item[2]), item[3], rng, HAWTHORN)
        elif kind == "house":
            _henhouse(p, f, house_u, house_v, house_long, rng)
        elif kind == "bin":
            _feed_bin(p, f, 36.0, 30.0, 7.5, (196, 200, 202))
        elif kind == "store":
            _feed_store(p, f, 33.0, 24.5, rng)
    a, b = segments[FRONT_RIGHT]
    _netting(p, f, a, b, out_of(a, b), land)
    a, b = segments[FRONT_LEFT]
    _netting(p, f, a, b, out_of(a, b), land, (gate,))
    _white_gate(p, f, _along(a, b, gate[0]), _along(a, b, gate[1]), 0.0)
    way = (gate[0] - 2.0, gate[1] + 2.0)
    _herd_hedges(
        p, f, segments, (FRONT_RIGHT, FRONT_LEFT), inside, land, {FRONT_LEFT: (way,)}, 1.8, 3.4
    )
    return p.sprite()


# The ranch's mink drawn big enough to tell, and its sign --------------------------------------

# A mink's fur: its colour, its sheen and the gloss along its back.
MINK_FURS: dict[str, tuple[RGB, RGB, RGB]] = {
    "dark": ((58, 40, 32), (96, 68, 50), (150, 116, 90)),
    "pastel": ((170, 138, 106), (198, 172, 140), (226, 208, 182)),
    "white": ((228, 224, 214), (244, 242, 236), (255, 255, 252)),
}


def _ranch_mink(
    p: Painter,
    x: float,
    y: float,
    fur: str,
    heading: float,
    pose: str,
    metre: float = 2.5 * BEAST,
) -> None:
    """A mink on (x, y), drawn five times its size (two and a half times BEAST) so it shows what the ranch
    keeps: a long slim low body on short legs, a small round head with tiny round ears and a
    white chin, and a long bushy tail; glossy dark brown, pale pastel or white; walking,
    bounding along with its back arched, or sitting up on its hind legs to look about."""
    base, sheen, gloss = MINK_FURS[fur]
    b = Pose(x, y, heading, metre)
    sitting = pose == "sit"
    _contact(p, b, -0.3 if sitting else -0.44, 0.1 if sitting else 0.3, 0.06, 0.34)
    if sitting:
        body = _smooth(
            [
                (-0.08, 0.0),
                (0.06, 0.0),
                (0.09, 0.1),
                (0.07, 0.22),
                (0.01, 0.28),
                (-0.06, 0.24),
                (-0.09, 0.1),
            ],
            2,
        )
        tail = _smooth(
            [
                (-0.05, 0.05),
                (-0.2, 0.02),
                (-0.32, 0.04),
                (-0.34, 0.08),
                (-0.22, 0.075),
                (-0.06, 0.1),
            ],
            2,
        )
        head = (0.04, 0.31)
        legs = [((0.03, 0.17), (0.09, 0.13)), ((-0.02, 0.03), (0.08, 0.0))]
    else:
        arch = 0.05 if pose == "run" else 0.0
        body = _smooth(
            [
                (-0.22, 0.07),
                (-0.1, 0.12 + arch),
                (0.06, 0.13 + arch * 0.7),
                (0.19, 0.115),
                (0.23, 0.08),
                (0.12, 0.045),
                (-0.08, 0.04 + arch * 0.4),
                (-0.21, 0.045),
            ],
            2,
        )
        tail = _smooth(
            [
                (-0.2, 0.1),
                (-0.32, 0.12 + arch * 0.6),
                (-0.45, 0.11 + arch),
                (-0.46, 0.075 + arch),
                (-0.32, 0.065),
                (-0.2, 0.055),
            ],
            2,
        )
        head = (0.27, 0.11)
        if pose == "run":
            legs = [((0.13, 0.06), (0.25, 0.0)), ((-0.12, 0.06), (-0.24, 0.0))]
        else:
            legs = [((0.13, 0.06), (0.15, 0.0)), ((-0.13, 0.06), (-0.14, 0.0))]
    m = metre
    for (lx, lz), (fx, fz) in legs:
        _bar(p, b.at(lx + 0.02, -0.04, lz), b.at(fx + 0.02, -0.04, fz), 0.035 * m, shade(base, 0.7))
    _part(p, b, tail, shade(base, 0.92))
    top = [(px, pz) for px, pz in tail if pz > (0.09 if not sitting else 0.06)]
    if len(top) > 2:
        _part(
            p,
            b,
            _smooth(top + [(top[-1][0], top[-1][1] - 0.015), (top[0][0], top[0][1] - 0.015)], 1),
            sheen,
        )
    back = (
        [(-0.2, 0.2), (0.2, 0.2), (0.2, 0.105), (-0.2, 0.105)]
        if not sitting
        else [(-0.02, 0.4), (0.12, 0.4), (0.12, 0.0), (-0.02, 0.0)]
    )
    under = (
        [(-0.5, 0.065), (0.5, 0.065), (0.5, -0.1), (-0.5, -0.1)]
        if not sitting
        else [(-0.2, 0.4), (-0.04, 0.4), (-0.04, 0.0), (-0.2, 0.0)]
    )
    _part(p, b, body, base, [(back, sheen)], [(under, SHADE_TONE, 0.25)])
    gloss_line = (
        [
            b.at(px, 0.0, pz)
            for px, pz in (
                (-0.14, 0.115),
                (0.0, 0.128 + (0.04 if pose == "run" else 0)),
                (0.14, 0.118),
            )
        ]
        if not sitting
        else [b.at(0.06, 0.0, z) for z in (0.08, 0.16, 0.22)]
    )
    for a_, c_ in pairwise(gloss_line):
        _bar(p, a_, c_, 0.012 * m, gloss)
    for (lx, lz), (fx, fz) in legs:
        _bar(p, b.at(lx, 0.04, lz), b.at(fx, 0.04, fz), 0.04 * m, shade(base, 0.85))
    hx, hz = head
    skull = _smooth(
        [
            (hx - 0.055, hz - 0.005),
            (hx - 0.035, hz + 0.045),
            (hx + 0.02, hz + 0.05),
            (hx + 0.065, hz + 0.02),
            (hx + 0.09, hz - 0.01),
            (hx + 0.055, hz - 0.035),
            (hx - 0.03, hz - 0.04),
        ],
        2,
    )
    neck = (
        [(hx - 0.1, hz - 0.03), (hx - 0.03, hz + 0.04), (hx, hz - 0.03), (hx - 0.06, hz - 0.07)]
        if not sitting
        else [
            (hx - 0.06, hz - 0.08),
            (hx - 0.03, hz + 0.02),
            (hx + 0.03, hz),
            (hx + 0.04, hz - 0.08),
        ]
    )
    _part(p, b, neck, base)
    chin = _blot(hx + 0.05, hz - 0.03, 0.022, 0.014, random.Random(3), 6)
    _part(
        p,
        b,
        skull,
        base,
        [
            (chin, (240, 236, 228) if fur != "white" else (250, 248, 244)),
            (_shifted(skull, -0.01, 0.03), sheen),
        ],
        [],
    )
    for side, dx in ((-1, -0.03), (1, -0.005)):
        ex, ey = b.at(hx + dx, side * 0.03, hz + 0.052)
        r = 0.022 * m
        p.ellipse(
            ex - r, ey - r * 0.9, ex + r, ey + r * 0.7, shade(base, 0.82 if side < 0 else 1.0)
        )
    nx, ny = b.at(hx + 0.088, 0.02, hz - 0.008)
    r = 0.012 * m
    p.blob(nx - r, ny - r, nx + r, ny + r, (40, 30, 28))
    ex, ey = b.at(hx + 0.035, 0.03, hz + 0.018)
    p.blob(ex - r, ey - r, ex + r, ey + r, (20, 16, 16) if fur != "dark" else (190, 160, 130))


def _peeking_mink(
    p: Painter, f: Frame, u: float, v: float, z: float, fur: str, metre: float = 2.5 * BEAST
) -> None:
    """A mink's head and shoulders peeking up out of a nest box whose top edge is at (u, v, z),
    drawn five times its size."""
    x, y = f.at(u, v, z)
    base, sheen, _ = MINK_FURS[fur]
    m = metre
    p.blob(x - 0.07 * m, y - 0.1 * m, x + 0.07 * m, y + 0.01 * m, base)
    p.blob(x - 0.06 * m, y - 0.2 * m, x + 0.06 * m, y - 0.08 * m, base)
    p.blob(x - 0.045 * m, y - 0.19 * m, x + 0.01 * m, y - 0.13 * m, sheen)
    for dx in (-0.045, 0.045):
        r = 0.022 * m
        p.ellipse(
            x + dx * m - r,
            y - 0.22 * m - r,
            x + dx * m + r,
            y - 0.22 * m + r * 0.8,
            shade(base, 0.9),
        )
    p.blob(x - 0.025 * m, y - 0.1 * m, x + 0.025 * m, y - 0.075 * m, (240, 236, 228))
    for dx in (-0.025, 0.025):
        r = 0.011 * m
        p.blob(
            x + dx * m - r, y - 0.155 * m - r, x + dx * m + r, y - 0.155 * m + r, (190, 160, 130)
        )
    _bar(p, (x - 0.09 * m, y), (x + 0.09 * m, y), 0.02 * m, NEST)


SIGN_CREAM: RGB = (236, 226, 196)
SIGN_FRAME: RGB = (70, 92, 64)
SIGN_POST: RGB = (98, 78, 58)


def _mink_sign(p: Painter, f: Frame, u: float, v: float) -> None:
    """An old-fashioned hanging sign by the ranch house's gate: a stout post with an arm and a
    brace turned to face the road, and from it on two short chains a board 4.2 by 2.4 m, framed
    in green, painted cream with a dark mink bounding along it, its bushy tail out behind, drawn
    big enough to read."""
    post, wide, low, high = 5.0, 4.2, 2.3, 4.7
    step = wide / math.sqrt(2)
    foot, top = f.at(u, v), f.at(u, v, post)
    _oval_glaze(
        p, foot[0] - 0.3 * M, foot[1] - 0.15 * M, foot[0] + 0.8 * M, foot[1] + 0.25 * M, CAST, 0.3
    )
    _bar(p, foot, top, 0.32 * M, SIGN_POST)
    _bar(p, foot, f.at(u, v, 0.4), 0.32 * M, shade(MOSS, 0.9))
    end = f.at(u + step + 0.5, v + step + 0.5, post - 0.15)
    _bar(p, f.at(u, v, post - 0.15), end, 0.22 * M, shade(SIGN_POST, 1.1))
    _bar(
        p,
        f.at(u, v, post - 1.4),
        f.at(u + 1.0, v + 1.0, post - 0.15),
        0.16 * M,
        shade(SIGN_POST, 0.9),
    )
    left, right = f.at(u + 0.35, v + 0.35)[0], f.at(u + 0.35 + step, v + 0.35 + step)[0]
    ground_y = f.at(u + 0.35, v + 0.35)[1]
    top_y, bottom_y = ground_y - high * M, ground_y - low * M
    for x in (left + 0.3 * M, right - 0.3 * M):
        _bar(
            p,
            (x, top_y),
            (x, f.at(u, v, post - 0.15)[1] + (x - foot[0]) * 0.0),
            0.07 * M,
            (60, 60, 64),
        )
    rim = 0.2 * M
    p.polygon(
        [
            (left + 0.12 * M, top_y - 0.1 * M),
            (right + 0.12 * M, top_y - 0.1 * M),
            (right + 0.12 * M, bottom_y - 0.1 * M),
            (left + 0.12 * M, bottom_y - 0.1 * M),
        ],
        shade(SIGN_FRAME, 0.6),
    )
    p.polygon([(left, top_y), (right, top_y), (right, bottom_y), (left, bottom_y)], SIGN_FRAME)
    p.polygon(
        [
            (left + rim, top_y + rim),
            (right - rim, top_y + rim),
            (right - rim, bottom_y - rim),
            (left + rim, bottom_y - rim),
        ],
        SIGN_CREAM,
    )
    w, h = right - left - 2 * rim - 0.4 * M, bottom_y - top_y - 2 * rim - 0.3 * M

    def on(x_: float, y_: float) -> Point:
        return left + rim + 0.2 * M + x_ * w, bottom_y - rim - 0.15 * M - y_ * h

    dark = (52, 38, 32)
    body = _smooth(
        [
            (0.2, 0.42),
            (0.34, 0.66),
            (0.55, 0.7),
            (0.7, 0.6),
            (0.76, 0.46),
            (0.6, 0.36),
            (0.4, 0.34),
            (0.24, 0.33),
        ],
        2,
    )
    tail = _smooth(
        [(0.24, 0.52), (0.12, 0.64), (0.0, 0.66), (-0.02, 0.54), (0.1, 0.46), (0.22, 0.4)], 2
    )
    head = _smooth(
        [
            (0.72, 0.48),
            (0.74, 0.66),
            (0.84, 0.72),
            (0.95, 0.62),
            (1.0, 0.52),
            (0.88, 0.45),
            (0.76, 0.42),
        ],
        2,
    )
    for shape in (tail, body, head):
        p.polygon([on(a_, c_) for a_, c_ in shape], dark)
    for ex in (0.79, 0.86):
        (x0, y0), (x1, y1) = on(ex - 0.03, 0.66), on(ex + 0.03, 0.78)
        p.ellipse(x0, y1, x1, y0, dark)
    for a_, c_ in (
        ((0.68, 0.42), (0.78, 0.06)),
        ((0.6, 0.4), (0.63, 0.06)),
        ((0.34, 0.38), (0.22, 0.06)),
        ((0.42, 0.38), (0.38, 0.06)),
    ):
        _bar(p, on(*a_), on(*c_), 0.16 * M, dark)
    ex, ey = on(0.88, 0.6)
    p.blob(ex - 0.06 * M, ey - 0.06 * M, ex + 0.06 * M, ey + 0.06 * M, SIGN_CREAM)


GUARD_POST: RGB = (150, 126, 96)


def _guard(
    p: Painter,
    f: Frame,
    start: tuple[float, float],
    end: tuple[float, float],
    rng: random.Random,
    gaps: tuple[tuple[float, float], ...] = (),
) -> None:
    """The ranch's guard fence from `start` to `end` (u, v): posts every 2.5 m, fine wire mesh
    1.6 m high between them, faint against the land, and a board along its foot so no mink that
    gets out can dig under it."""
    (u0, v0), (u1, v1) = start, end
    long = math.hypot(u1 - u0, v1 - v0)
    tone = 1.0 if abs(u1 - u0) >= abs(v1 - v0) else SHADED

    def at(t: float, z: float) -> Point:
        return f.at(u0 + (u1 - u0) * t / long, v0 + (v1 - v0) * t / long, z)

    for a, b in _runs(long, gaps):
        p.glaze([at(a, 0), at(b, 0), at(b, 1.6), at(a, 1.6)], shade(MESH, tone), 0.14)
        for z in (0.8, 1.6):
            _bar(p, at(a, z), at(b, z), 0.045 * M, shade(MESH, 1.12 * tone))
        _bar(p, at(a, 0.14), at(b, 0.14), 0.26 * M, shade(GUARD_POST, 0.95 * tone))
        count = max(1, round((b - a) / 2.5))
        for k in range(count + 1):
            t = a + (b - a) * k / count
            _bar(
                p, at(t, 0), at(t, 1.7), 0.12 * M, shade(GUARD_POST, tone * rng.uniform(0.9, 1.05))
            )


def mink_farm() -> Sprite:
    """A mink ranch sitting in the green countryside: six long low sheds of dark felt on posts
    in rows, open along their sides over wire pens raised on legs with a nest box on each, on
    sand raked ragged between them, all inside a guard fence of fine mesh that runs round the
    cell level with the roads along its edges, with bushes and rank grass of the hedgerow along
    the outside of it; beside it, out on the grass, the rancher's cream weatherboarded house
    with a white picket fence round its front garden and a path out through its gate, and
    behind it the brown feed house with its fish barrels and a white cold store, the ground
    trodden at their doors, a hedge and a tree behind them, a track to the ranch's gate; the
    feed cart out on an alley, and dark brown mink, drawn twice their size (BEAST), running and
    sitting up on the sand by the pens."""
    rng = random.Random(11)
    land = random.Random(21)
    side = 41.0
    p = Painter(80, 72, (40, 44))
    f = _holding(side, side)
    inside = (25.5, 20.5)
    ring = _herd_hex((20.5, 20.5))
    segments = _segments(ring)
    sheds_u, shed_long = 13.0, 26.5
    rows = [2.8 + 6.55 * k for k in range(6)]
    yard_side = (
        _herd_meet((10.0, 20.0), (10.0, 60.0), ring),
        _herd_meet((10.0, 20.0), (10.0, -20.0), ring),
    )
    back_corner, front_corner = yard_side
    gate = (back_corner[1] - 10.5, back_corner[1] - 7.1)
    gate_mid = _along(*yard_side, sum(gate) / 2)
    guarded_back = (segments[BACK_RIGHT][0], back_corner)
    guarded_left = (front_corner, segments[LEFT][1])
    _herd_lay(
        p,
        f,
        _herd_rough(
            [
                (u, v, 3.6)
                for u in (14.5, 20.5, 26.5, 32.5, 37.5)
                for v in (2.2, 9.0, 15.5, 22.0, 28.5, 35.0, 39.0)
            ]
            + [(11.8, v, 1.8) for v in (3, 8, 13, 18, 23, 28, 33, 38)],
            land,
            6,
        ),
        "sand",
        4,
        0.55,
    )
    _herd_lay(
        p,
        f,
        _herd_rough(
            [
                (5.8, 24.4, 2.2),
                (5.0, 31.6, 2.0),
                (8.0, 18.0, 1.8),
                (gate_mid[0] - 1.2, gate_mid[1], 1.8),
            ],
            land,
            5,
        ),
        "earth",
        3,
        0.6,
    )
    paths = []
    for off in (-0.5, 0.5):
        paths += _herd_track(
            [(5.5, 10.0 + off), (7.2, 15.5 + off), (gate_mid[0] - 0.4, gate_mid[1] + off)],
            0.7,
            land,
        )
    paths += _herd_track([(5.8, -1.6), (6.4, -4.0), (5.8, -6.6)], 1.1, land, 3.0)
    _herd_lay(p, f, paths + [(5.8, -1.0, 0.8)], "earth", 3, 0.6)
    _tree(p, *f.at(-1.6, 37.6), 2)
    holes = ((-1.0, 2.2), (math.dist(*guarded_back) - 2.0, math.dist(*guarded_back) + 1.0))
    for a, b in (segments[RIGHT], guarded_back):
        reach = 0.9 if (a, b) == segments[RIGHT] else 1.9
        _hedgerow(p, f, a, b, reach * _outside(a, b, inside), land, holes, 2.5, HAWTHORN)
    a, b = segments[BACK_RIGHT][1], back_corner
    _hedgerow(p, f, b, a, 0.0, land, ((-1.0, 1.5),), 2.6, HAWTHORN)
    a, b = segments[BACK_LEFT]
    _hedgerow(p, f, a, b, 0.0, land, ((-1.0, 1.0), (math.dist(a, b) - 9.0, 99.0)), 2.6, HAWTHORN)
    _guard(p, f, *segments[RIGHT], land)
    _guard(p, f, *guarded_back, land)
    _guard(p, f, *guarded_left, land)
    _guard(p, f, *yard_side, land, (gate,))
    _white_gate(p, f, _along(*yard_side, gate[0]), _along(*yard_side, gate[1]), 0.0)
    _cold_store(p, f, 1.4, 33.4, rng)
    _feed_house(p, f, 1.6, 25.6, rng)
    for a, b in (segments[FRONT_LEFT], segments[FRONT_RIGHT]):
        _edge_tufts(p, f, a, b, 0.8 * _outside(a, b, inside), land, 2.6, (), (BUTTERCUP,))
    _edge_tufts(
        p,
        f,
        *yard_side,
        0.8 * _outside(*yard_side, inside),
        land,
        2.6,
        ((gate[0] - 1, gate[1] + 1),),
        (BUTTERCUP,),
    )
    mink_: list[tuple[float, float, int, bool]] = []
    for row in rows:
        for _ in range(2):
            mink_.append(
                (
                    rng.uniform(10.8, 12.2),
                    row + rng.uniform(-1.5, 4.5),
                    rng.choice((-1, 1)),
                    rng.random() < 0.4,
                )
            )
        mink_.append(
            (
                sheds_u + shed_long + rng.uniform(0.4, 0.9),
                row + rng.uniform(1.0, 2.6),
                rng.choice((-1, 1)),
                rng.random() < 0.5,
            )
        )
    cart = (sheds_u + 9.0, rows[3] - 1.8)
    drawn: set[int] = set()

    def run_about(behind: float) -> None:
        for i, (u, v, facing, standing) in sorted(
            enumerate(mink_), key=lambda t: t[1][0] - t[1][1]
        ):
            if i not in drawn and v > behind:
                _mink(p, *f.at(u, v), facing, standing)
                drawn.add(i)

    _ranch_mink(p, *f.at(8.6, 16.4), "dark", math.pi - 0.3, "run")
    for row in reversed(rows):
        run_about(row + 3.0)
        if row == rows[3]:
            _feed_cart(p, f, *cart)
        _mink_shed(p, f, sheds_u, row, shed_long, rng)
    for s, fur in ((1.6, "dark"), (6.9, "pastel"), (18.3, "dark")):
        _peeking_mink(p, f, sheds_u + s, rows[0] + 0.05, 1.24, fur)
    run_about(-1.0)
    for u, v, fur, heading, pose in (
        (16.2, 1.5, "dark", 0.2, "run"),
        (21.6, 1.7, "dark", math.pi, "sit"),
        (24.8, 1.2, "white", 0.3, "walk"),
        (29.6, 1.8, "pastel", math.pi - 0.2, "sit"),
        (34.4, 1.3, "dark", math.pi + 0.3, "walk"),
    ):
        _ranch_mink(p, *f.at(u, v), fur, heading, pose)
    _ranch_house(p, f, 2.4, 1.4, rng)
    garden = [(2.2, 0.8), (2.2, -2.4), (9.6, -2.4), (9.6, 0.8)]
    for (a, b), gaps in zip(pairwise(garden), ((), ((2.8, 4.0),), ()), strict=True):
        _picket(p, f, a, b, gaps)
    for k, (bu, bv) in enumerate(((3.0, -1.6), (9.0, -0.4), (2.9, -0.3))):
        _bush(p, *f.at(bu, bv), 0.7 + 0.15 * k, rng, (232, 120, 150) if k == 1 else HAWTHORN)
    _ranch_mink(p, *f.at(7.6, -1.0), "dark", 0.0, "sit")
    _mink_sign(p, f, 6.6, -3.0)
    for i in (FRONT_RIGHT, FRONT_LEFT):
        _guard(p, f, *segments[i], land)
    a, b = segments[FRONT_LEFT]
    _hedgerow(
        p,
        f,
        a,
        b,
        1.6 * _outside(a, b, inside),
        land,
        ((-1.0, 20.0), (math.dist(a, b) - 2.2, 99.0)),
        3.6,
    )
    a, b = segments[FRONT_RIGHT]
    _hedgerow(
        p,
        f,
        a,
        b,
        1.6 * _outside(a, b, inside),
        land,
        ((-1.0, 2.2), (math.dist(a, b) - 2.2, 99.0)),
        3.6,
    )
    return p.sprite()
