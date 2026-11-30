"""A silk farm, measured in metres by the house (parts.METRE): a magnanerie, the tall ivory
rearing house of the silk country, its floors of silkworm racks aired through rows of small
windows and louvred vents and a louvred lantern along its ridge; an open shed of racks of reed
trays, the worms on their mulberry leaves; baskets of white and golden cocoons by the door; a
woman reeling silk at a steaming basin; skeins of raw silk hung to dry; and the pollarded
mulberry trees whose leaves feed the worms, one being stripped into baskets."""

import math
import random
from itertools import pairwise

from railroads.ui.pixel.art.farms import _floored
from railroads.ui.pixel.art.furs_and_cocoa import (
    CAST,
    _cast,
    _foliage,
    _gable_roof,
    _oval_glaze,
    _trodden,
)
from railroads.ui.pixel.art.homes import (
    Face,
    Frame,
    Wall,
    _arch_head,
    _casement,
    _door,
    _hall,
    _ledge,
    _pane,
    _quoins,
    _rod,
)
from railroads.ui.pixel.art.painter import RGB, Painter, Point, Sprite, shade
from railroads.ui.pixel.art.parts import METRE, _bar, _turned

M = METRE

IVORY_WASH: RGB = (236, 226, 200)
STONE_DRESSING: RGB = (198, 186, 160)
MULBERRY_SHUTTER: RGB = (92, 126, 72)
FADED_TILE: RGB = (172, 112, 84)
LOUVRE_DARK: RGB = (46, 40, 36)
SLAT: RGB = (176, 160, 128)
OAK_DOOR: RGB = (110, 78, 52)
COCOON_WHITE: RGB = (246, 242, 230)
COCOON_GOLD: RGB = (236, 204, 116)
WICKER: RGB = (194, 160, 102)
SKEINS: tuple[RGB, ...] = (
    (246, 242, 230),
    (238, 210, 128),
    (234, 226, 204),
    (212, 224, 170),
    (244, 232, 196),
)
MULBERRY_LEAVES: tuple[RGB, RGB, RGB] = ((46, 90, 36), (82, 134, 50), (136, 176, 80))
MULBERRY_FRUIT: RGB = (72, 30, 58)
MULBERRY_BARK: RGB = (110, 96, 80)
REED: RGB = (196, 172, 120)
RACK_WOOD: RGB = (138, 104, 70)
COPPER: RGB = (196, 116, 66)
HEARTH: RGB = (176, 150, 124)
IRON: RGB = (64, 64, 68)
STEAM: RGB = (236, 236, 240)


def _silk_vent(p: Painter, face: Face, s: float, z: float, wide: float, tall: float) -> None:
    """A small louvred vent `wide` by `tall` centred `s` along a wall with its foot `z` up, such
    as airs a rearing floor: slats slanting across a dark hole in a frame of dressed stone."""
    s0, s1 = s - wide / 2, s + wide / 2
    _pane(p, face, s0 - 0.08, s1 + 0.08, z - 0.08, z + tall + 0.08, STONE_DRESSING)
    _pane(p, face, s0, s1, z, z + tall, LOUVRE_DARK)
    zz = z + 0.06
    while zz < z + tall - 0.04:
        _rod(p, face, (s0, zz), (s1, zz + 0.05), 0.06, SLAT)
        zz += 0.12


def _ridge_lantern(
    p: Painter,
    f: Frame,
    span: tuple[float, float],
    mid: float,
    ridge: float,
    k: float,
    rng: random.Random,
) -> None:
    """A louvred lantern astride a roof's ridge, which runs `mid` back and `ridge` up, from
    `span[0]` to `span[1]` along it, through which the warm air of the rearing floors goes out:
    low walls of louvres 1.5 m apart under a little gable roof of its own, on a roof falling `k`
    a metre either side of its ridge."""
    u0, u1 = span
    deep = 1.5
    half = deep / 2
    v0 = mid - half
    zb = ridge - half * k
    high = 0.9
    top = ridge + high
    lit = Face(f, u0, v0, True)
    long = u1 - u0
    p.polygon(
        [lit.at(0, zb), lit.at(long, zb), lit.at(long, top), lit.at(0, top)],
        lit.tone(shade(FADED_TILE, 0.8)),
    )
    end = Face(f, u1, v0, False)
    p.polygon(
        [end.at(0, zb), end.at(half, ridge), end.at(deep, zb), end.at(deep, top), end.at(0, top)],
        end.tone(shade(FADED_TILE, 0.8)),
    )
    for face, width, low in ((lit, long, zb), (end, deep, ridge)):
        _pane(p, face, 0.12, width - 0.12, low + 0.1, top - 0.08, LOUVRE_DARK)
        z = low + 0.18
        while z < top - 0.12:
            _rod(p, face, (0.12, z), (width - 0.12, z + 0.06), 0.07, SLAT)
            z += 0.16
        bays = max(1, round(width / 1.6))
        for i in range(bays + 1):
            s = 0.06 + i * (width - 0.12) / bays
            _rod(p, face, (s, low), (s, top), 0.1, shade(SLAT, 0.8))
    g = Frame(*f.at(u0, v0, top))
    _gable_roof(
        p,
        g,
        long,
        deep,
        0.0,
        0.6,
        FADED_TILE,
        "pantile",
        shade(FADED_TILE, 0.8),
        rng,
        eave=0.3,
        verge=0.25,
    )


def _magnanerie(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """The magnanerie, 12 by 7 m and three floors high: walls washed ivory over a stone plinth,
    dressed stones up its corners and string courses between its floors; a wide arched door and
    two windows on the ground floor, and on the two rearing floors over it a row of small
    windows each behind mulberry-green shutters with a louvred vent under it; small windows and
    a louvred oculus in its gable, and a lantern of louvres astride the ridge of its roof of old
    clay tiles."""
    long, deep, high, rise = 12.0, 7.0, 8.6, 2.6
    floors = (0.0, 3.0, 5.8)
    g = Frame(*f.at(u, v))
    _cast(p, g, (0, long, -2.5, deep), high + rise * 0.6)
    lit, side = _hall(p, g, (0, long, 0, deep), 0, high, IVORY_WASH)
    for face, width in ((lit, long), (side, deep)):
        _pane(p, face, 0, width, 0, 0.6, STONE_DRESSING, k=0.92)
        _ledge(p, face, 0, width, 0.62, 0.06, 0.1, STONE_DRESSING)
        for z in floors[1:]:
            _ledge(p, face, 0, width, z, 0.08, 0.14, STONE_DRESSING)
        _quoins(p, face, width, 0.6, high, STONE_DRESSING)
    for face, spots in (
        (lit, (1.4, 2.95, 4.5, 6.0, 7.5, 9.05, 10.6)),
        (side, (1.6, 3.5, 5.4)),
    ):
        for s in spots:
            for z in floors[1:]:
                _casement(
                    p,
                    face,
                    s,
                    z + 0.95,
                    z + 2.15,
                    0.8,
                    IVORY_WASH,
                    STONE_DRESSING,
                    shutters=MULBERRY_SHUTTER,
                )
                _silk_vent(p, face, s, z + 0.25, 0.46, 0.4)
    for face, s in ((lit, 2.6), (lit, 9.4), (side, 3.5)):
        _casement(
            p,
            face,
            s,
            0.95,
            2.2,
            0.9,
            IVORY_WASH,
            STONE_DRESSING,
            shutters=MULBERRY_SHUTTER,
        )
    _door(p, lit, 6.0, 1.7, 0.0, 2.4, IVORY_WASH, OAK_DOOR, STONE_DRESSING, planks=True)
    _arch_head(p, lit, 6.0, 2.5, 1.9, STONE_DRESSING)

    def gable(wall: Wall) -> None:
        face = wall.face
        c = (deep / 2, high + rise * 0.42)
        r = 0.55
        turns = [2 * math.pi * i / 16 for i in range(16)]
        for grow, colour in ((1.25, STONE_DRESSING), (1.0, LOUVRE_DARK)):
            ring = [
                face.at(c[0] + r * grow * math.cos(t), c[1] + r * grow * math.sin(t)) for t in turns
            ]
            p.polygon(ring, face.tone(colour))
        z = c[1] - r + 0.12
        while z < c[1] + r - 0.08:
            w = math.sqrt(max(0.0, r * r - (z - c[1]) ** 2))
            _rod(p, face, (c[0] - w, z), (c[0] + w, z + 0.05), 0.07, SLAT)
            z += 0.14

    _gable_roof(
        p,
        g,
        long,
        deep,
        high,
        rise,
        FADED_TILE,
        "pantile",
        IVORY_WASH,
        rng,
        eave=0.45,
        verge=0.35,
        dress_gable=gable,
        board=shade(FADED_TILE, 0.7),
    )
    _ridge_lantern(p, g, (2.5, 9.5), deep / 2, high + rise, rise / (deep / 2), rng)


def _tray_tier(
    p: Painter,
    f: Frame,
    u0: float,
    u1: float,
    v0: float,
    v1: float,
    z: float,
    rng: random.Random,
    cocoons: bool,
) -> None:
    """One reed tray of a rack from `u0` to `u1` and `v0` to `v1`, `z` up: its rim of reed, and
    on it the worms, white on a litter of mulberry leaves, or the brushwood they climb to spin
    their white and golden cocoons in."""
    a = f.at
    dim = 0.84
    floor = shade(REED, 0.8) if cocoons else shade(MULBERRY_LEAVES[0], 0.9)
    p.polygon([a(u0, v0, z), a(u1, v0, z), a(u1, v1, z), a(u0, v1, z)], floor)
    if cocoons:
        for _ in range(int((u1 - u0) * 5)):
            uu = rng.uniform(u0 + 0.1, u1 - 0.1)
            vv = rng.uniform(v0 + 0.1, v1 - 0.1)
            x, y = a(uu, vv, z)
            _bar(
                p, (x, y), (x + rng.uniform(-0.12, 0.12) * M, y - 0.22 * M), 0.04 * M, (120, 92, 62)
            )
        for _ in range(int((u1 - u0) * 9)):
            uu = rng.uniform(u0 + 0.1, u1 - 0.1)
            vv = rng.uniform(v0 + 0.1, v1 - 0.1)
            x, y = a(uu, vv, z + rng.uniform(0.05, 0.2))
            c = COCOON_GOLD if rng.random() < 0.35 else COCOON_WHITE
            p.blob(x - 0.07 * M, y - 0.045 * M, x + 0.07 * M, y + 0.045 * M, c)
    else:
        for _ in range(int((u1 - u0) * (v1 - v0) * 12)):
            uu = rng.uniform(u0 + 0.08, u1 - 0.08)
            vv = rng.uniform(v0 + 0.08, v1 - 0.08)
            x, y = a(uu, vv, z + 0.03)
            c = shade(MULBERRY_LEAVES[rng.randint(1, 2)], dim)
            p.blob(x - 0.13 * M, y - 0.07 * M, x + 0.13 * M, y + 0.07 * M, c)
        for _ in range(int((u1 - u0) * (v1 - v0) * 2.5)):
            uu = rng.uniform(u0 + 0.1, u1 - 0.1)
            vv = rng.uniform(v0 + 0.1, v1 - 0.1)
            x, y = a(uu, vv, z + 0.05)
            d = rng.choice((-1, 1)) * 0.09 * M
            _bar(
                p, (x - d, y - 0.02 * M), (x + d, y + 0.02 * M), 0.05 * M, shade(COCOON_WHITE, dim)
            )
    lit = Face(f, u0, v0, True)
    _pane(p, lit, 0, u1 - u0, z - 0.07, z + 0.03, shade(REED, dim))
    _rod(p, lit, (0, z + 0.02), (u1 - u0, z + 0.02), 0.025, shade(REED, dim * 1.12))


def _tray_rack(
    p: Painter, f: Frame, u0: float, u1: float, v0: float, v1: float, rng: random.Random
) -> None:
    """A rack of reed trays from `u0` to `u1` and `v0` to `v1` on a frame of poles, six tiers
    from the floor to over a man's head: the worms feeding on leaves on the lower tiers, the
    brushwood of their cocoons on the top one."""
    tiers = [0.35 + 0.38 * k for k in range(6)]
    top = tiers[-1] + 0.25
    back = Face(f, u0, v1, True)
    posts = [0.05, (u1 - u0) / 2, u1 - u0 - 0.05]
    for s in posts:
        _rod(p, back, (s, 0), (s, top), 0.08, shade(RACK_WOOD, 0.8))
    for k, z in enumerate(tiers):
        _tray_tier(p, f, u0, u1, v0, v1, z, rng, k == len(tiers) - 1)
    front = Face(f, u0, v0, True)
    for s in posts:
        _rod(p, front, (s, 0), (s, top), 0.09, RACK_WOOD)


def _rearing_shed(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """An open-sided shed 8 by 4.4 m where the worms are reared in summer: two racks of reed
    trays on an earth floor under a roof of old clay tiles on timber posts, closed by a boarded
    wall at its back and its far end."""
    long, deep, eave, rise = 8.0, 4.4, 3.0, 1.3
    g = Frame(*f.at(u, v))
    _cast(p, g, (0, long, -1.0, deep), eave + rise * 0.5)
    a = g.at
    _floored(p, [a(0, 0), a(long, 0), a(long, deep), a(0, deep)], "earth", 7)
    back = Face(g, 0, deep, True)
    _pane(p, back, 0, long, 0, eave, shade(RACK_WOOD, 0.55))
    s = 0.3
    while s < long:
        _rod(p, back, (s, 0), (s, eave), 0.04, shade(RACK_WOOD, 0.45))
        s += 0.3
    left = Face(g, 0, 0, False)
    p.polygon(
        [left.at(0, 0), left.at(deep, 0), left.at(deep, eave), left.at(0, eave)],
        shade(RACK_WOOD, 0.62),
    )
    _tray_rack(p, g, 0.4, long - 0.4, 2.7, 3.9, rng)
    _tray_rack(p, g, 0.4, long - 0.4, 0.7, 1.9, rng)
    lit = Face(g, 0, 0, True)
    for s in (0.1, long / 2, long - 0.1):
        _rod(p, lit, (s, 0), (s, eave), 0.2, RACK_WOOD)
    end = Face(g, long, 0, False)
    for s in (0.1, deep - 0.1):
        _rod(p, end, (s, 0), (s, eave), 0.2, RACK_WOOD)
    _rod(p, lit, (0, eave - 0.1), (long, eave - 0.1), 0.18, shade(RACK_WOOD, 0.9))
    _rod(p, end, (0, eave - 0.1), (deep, eave - 0.1), 0.18, shade(RACK_WOOD, 0.9))
    _gable_roof(
        p,
        g,
        long,
        deep,
        eave,
        rise,
        FADED_TILE,
        "pantile",
        shade(RACK_WOOD, 0.85),
        rng,
        eave=0.4,
        verge=0.3,
        board=shade(RACK_WOOD, 0.7),
    )


def _cocoon_basket(
    p: Painter, x: float, y: float, r: float, gold: float, rng: random.Random
) -> None:
    """A low round basket of straw-coloured wicker `r` metres across its rim standing on (x, y),
    heaped high with cocoons, white and, `gold` of them, golden, each lit on its upper left."""
    rx, tall = r * M, 0.3 * M
    _oval_glaze(p, x - rx * 1.1, y - rx * 0.32, x + rx * 1.4, y + rx * 0.5, CAST, 0.3)
    _turned(p, x, y, [(0, rx * 0.82), (tall, rx)], WICKER)
    for k in range(1, 3):
        h = tall * k / 3
        w = rx * (0.82 + 0.18 * k / 3)
        arc = [
            (x + w * math.cos(t), y - h + w / 2 * math.sin(t))
            for t in [math.pi * i / 10 for i in range(11)]
        ]
        for a0, a1 in pairwise(arc):
            _bar(p, a0, a1, 0.035 * M, shade(WICKER, 0.74))
    top = y - tall
    p.blob(x - rx, top - rx / 2, x + rx, top + rx / 2, shade(WICKER, 1.12))
    dome = 0.42 * M
    tone = COCOON_GOLD if gold > 0.5 else COCOON_WHITE
    p.blob(x - rx * 0.94, top - rx * 0.44 - dome, x + rx * 0.94, top + rx * 0.4, shade(tone, 0.8))
    spots = []
    for _ in range(int(r * 70)):
        t = rng.uniform(0, 2 * math.pi)
        d = math.sqrt(rng.uniform(0, 1))
        cx = x + rx * 0.86 * d * math.cos(t)
        cy = top - dome * (1 - d * d) + rx * 0.4 * d * math.sin(t)
        spots.append((cx, cy, t, d))
    w = 0.085 * M
    for cx, cy, t, d in sorted(spots, key=lambda s: s[1]):
        c = COCOON_GOLD if rng.random() < gold else COCOON_WHITE
        lit = -0.22 * d * (math.cos(t) + math.sin(t)) + rng.uniform(-0.05, 0.05)
        angle = rng.uniform(0, math.pi)
        dx, dy = math.cos(angle) * w, math.sin(angle) * w * 0.5
        _bar(
            p,
            (cx - dx, cy - dy + 0.03 * M),
            (cx + dx, cy + dy + 0.03 * M),
            0.11 * M,
            shade(c, 0.66),
        )
        _bar(p, (cx - dx, cy - dy), (cx + dx, cy + dy), 0.1 * M, shade(c, 0.96 + lit))
        p.blob(cx - w * 0.45, cy - w * 0.4, cx + w * 0.1, cy + w * 0.05, shade(c, 1.08 + lit))


def _leaf_basket(p: Painter, x: float, y: float, rng: random.Random) -> None:
    """A tall wicker basket for gathering mulberry leaves, standing on (x, y), heaped with them."""
    rx, tall = 0.42 * M, 0.9 * M
    _oval_glaze(p, x - rx * 1.1, y - rx * 0.3, x + rx * 1.5, y + rx * 0.5, CAST, 0.3)
    _turned(p, x, y, [(0, rx * 0.68), (tall, rx)], WICKER)
    for k in range(1, 6):
        h = tall * k / 6
        w = rx * (0.68 + 0.32 * k / 6)
        _bar(p, (x - w, y - h), (x + w, y - h), 0.035 * M, shade(WICKER, 0.72))
    _bar(
        p,
        (x - rx * 0.55, y - tall * 0.08),
        (x - rx * 0.75, y - tall),
        0.05 * M,
        shade(WICKER, 1.12),
    )
    _foliage(p, x, y - tall - 0.16 * M, rx * 1.1, rx * 0.7, MULBERRY_LEAVES, 0.3 * M, rng, 18)


def _leaf_picker(p: Painter, x: float, y: float) -> None:
    """A man 1.7 m tall standing on a ladder's rung at (x, y), his back to the viewer, reaching
    up into the shoots: brown trousers, a white shirt, a wide straw hat and a sack slung at his
    hip for the leaves."""
    m = M
    trousers: RGB = (104, 82, 62)
    shirt: RGB = (236, 232, 222)
    straw: RGB = (226, 198, 128)
    for side in (-1, 1):
        _bar(
            p,
            (x + side * 0.1 * m, y),
            (x + side * 0.08 * m, y - 0.85 * m),
            0.14 * m,
            shade(trousers, 1.0 if side < 0 else 0.8),
        )
    p.polygon(
        [
            (x - 0.19 * m, y - 0.82 * m),
            (x + 0.19 * m, y - 0.82 * m),
            (x + 0.21 * m, y - 1.4 * m),
            (x - 0.21 * m, y - 1.4 * m),
        ],
        shirt,
    )
    p.polygon(
        [
            (x + 0.05 * m, y - 0.82 * m),
            (x + 0.19 * m, y - 0.82 * m),
            (x + 0.21 * m, y - 1.4 * m),
            (x + 0.07 * m, y - 1.4 * m),
        ],
        shade(shirt, 0.82),
    )
    _bar(p, (x + 0.2 * m, y - 1.35 * m), (x + 0.45 * m, y - 1.95 * m), 0.1 * m, shirt)
    _bar(p, (x - 0.2 * m, y - 1.3 * m), (x - 0.3 * m, y - 0.95 * m), 0.1 * m, shade(shirt, 0.92))
    p.ellipse(x + 0.12 * m, y - 1.05 * m, x + 0.42 * m, y - 0.65 * m, (200, 178, 128))
    p.blob(x - 0.11 * m, y - 1.62 * m, x + 0.11 * m, y - 1.4 * m, (98, 72, 54))
    p.blob(x - 0.3 * m, y - 1.66 * m, x + 0.3 * m, y - 1.5 * m, straw)
    p.blob(x - 0.13 * m, y - 1.78 * m, x + 0.13 * m, y - 1.56 * m, shade(straw, 1.06))


def _skein_line(p: Painter, f: Frame, u0: float, u1: float, v: float, rng: random.Random) -> None:
    """A pole on two posts from `u0` to `u1` along the ground at `v`, 2 m up, hung with skeins of
    raw silk drying: twisted hanks of ivory, golden, cream and pale green."""
    face = Face(f, u0, v, True)
    long = u1 - u0
    high = 2.3
    for s in (0.0, long):
        x, y = face.at(s, 0)
        _oval_glaze(p, x - 0.2 * M, y - 0.06 * M, x + 0.35 * M, y + 0.1 * M, CAST, 0.3)
        _rod(p, face, (s, 0), (s, high + 0.1), 0.11, RACK_WOOD)
    count = int(long / 0.42)
    for k in range(count):
        s = 0.3 + (long - 0.6) * k / max(1, count - 1)
        colour = SKEINS[(k * 3 + rng.randint(0, 1)) % len(SKEINS)]
        drop = rng.uniform(0.95, 1.1)
        x, y = face.at(s, high)
        w = 0.16 * M
        h = drop * M
        p.polygon(
            [
                (x - w, y),
                (x + w, y),
                (x + w * 0.85, y + h * 0.9),
                (x, y + h),
                (x - w * 0.85, y + h * 0.9),
            ],
            face.tone(colour),
            shade(colour, 0.72),
        )
        _bar(
            p,
            (x - w * 0.35, y + 0.08 * M),
            (x - w * 0.1, y + h * 0.9),
            0.05 * M,
            shade(colour, 1.08),
        )
        _bar(
            p,
            (x + w * 0.45, y + 0.08 * M),
            (x + w * 0.3, y + h * 0.88),
            0.04 * M,
            shade(colour, 0.8),
        )
        _bar(
            p,
            (x - w * 0.9, y + h * 0.3),
            (x + w * 0.9, y + h * 0.36),
            0.03 * M,
            shade(colour, 0.84),
        )
    _rod(p, face, (-0.1, high), (long + 0.1, high), 0.08, shade(RACK_WOOD, 1.1))


def _reeler(p: Painter, x: float, y: float) -> None:
    """A woman 1.6 m tall standing at (x, y) facing the viewer, reaching down into the basin in
    front of her: a dark skirt under a pale apron, a white blouse with its sleeves rolled up and
    a madder-red kerchief over her hair."""
    m = M
    skirt: RGB = (64, 62, 86)
    blouse: RGB = (238, 234, 224)
    skin: RGB = (214, 168, 128)
    kerchief: RGB = (176, 62, 52)
    p.polygon(
        [
            (x - 0.3 * m, y),
            (x + 0.3 * m, y),
            (x + 0.19 * m, y - 0.9 * m),
            (x - 0.19 * m, y - 0.9 * m),
        ],
        skirt,
    )
    p.polygon(
        [
            (x + 0.05 * m, y),
            (x + 0.3 * m, y),
            (x + 0.19 * m, y - 0.9 * m),
            (x + 0.07 * m, y - 0.9 * m),
        ],
        shade(skirt, 0.78),
    )
    p.polygon(
        [
            (x - 0.17 * m, y - 0.1 * m),
            (x + 0.17 * m, y - 0.1 * m),
            (x + 0.13 * m, y - 0.95 * m),
            (x - 0.13 * m, y - 0.95 * m),
        ],
        (224, 214, 190),
    )
    p.polygon(
        [
            (x - 0.19 * m, y - 0.9 * m),
            (x + 0.19 * m, y - 0.9 * m),
            (x + 0.21 * m, y - 1.33 * m),
            (x - 0.21 * m, y - 1.33 * m),
        ],
        blouse,
    )
    p.polygon(
        [
            (x + 0.05 * m, y - 0.9 * m),
            (x + 0.19 * m, y - 0.9 * m),
            (x + 0.21 * m, y - 1.33 * m),
            (x + 0.07 * m, y - 1.33 * m),
        ],
        shade(blouse, 0.82),
    )
    for side in (-1, 1):
        _bar(
            p,
            (x + side * 0.2 * m, y - 1.3 * m),
            (x + side * 0.27 * m, y - 1.05 * m),
            0.1 * m,
            blouse,
        )
        _bar(
            p,
            (x + side * 0.27 * m, y - 1.05 * m),
            (x + side * 0.16 * m, y - 0.86 * m),
            0.08 * m,
            skin,
        )
    _bar(p, (x, y - 1.33 * m), (x, y - 1.4 * m), 0.08 * m, shade(skin, 0.9))
    p.blob(x - 0.11 * m, y - 1.62 * m, x + 0.11 * m, y - 1.38 * m, skin)
    p.polygon(
        [
            (x - 0.13 * m, y - 1.5 * m),
            (x - 0.1 * m, y - 1.64 * m),
            (x + 0.1 * m, y - 1.64 * m),
            (x + 0.13 * m, y - 1.5 * m),
            (x + 0.08 * m, y - 1.42 * m),
            (x - 0.08 * m, y - 1.42 * m),
        ],
        kerchief,
    )
    p.blob(x - 0.08 * m, y - 1.55 * m, x + 0.08 * m, y - 1.4 * m, skin)


def _steam(p: Painter, x: float, y: float, puffs: int, size: float) -> None:
    """Wisps of steam rising from (x, y), thinning as they go."""
    for k in range(puffs):
        r = size * (0.5 + 0.25 * k) * M
        cx = x + (0.15 * k + 0.1 * (k % 2)) * M
        cy = y - (0.35 + 0.42 * k) * M
        _oval_glaze(p, cx - r, cy - r * 0.7, cx + r, cy + r * 0.7, STEAM, max(0.15, 0.7 - 0.16 * k))


def _reeling_basin(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """Where the silk is reeled: a hearth of stone 1.5 by 1 m, its copper basin of steaming
    water with cocoons bobbing in it, a little copper boiler beside it under an iron flue, a
    woman reeling at it, and the wooden reel behind her, wound with raw silk."""
    g = Frame(*f.at(u, v))
    a = g.at
    long, deep, high = 1.5, 1.0, 0.85
    _cast(p, g, (0, long, 0, deep), high, 0.3)
    _reeler(p, *a(0.75, deep + 0.45))
    boiler = a(-0.6, 0.5)
    _turned(
        p,
        boiler[0],
        boiler[1],
        [(0, 0.38 * M), (1.25 * M, 0.38 * M), (1.45 * M, 0.2 * M)],
        COPPER,
        shade(COPPER, 0.8),
    )
    _bar(p, (boiler[0], boiler[1] - 1.4 * M), (boiler[0], boiler[1] - 3.1 * M), 0.12 * M, IRON)
    _bar(
        p,
        (boiler[0] - 0.03 * M, boiler[1] - 1.4 * M),
        (boiler[0] - 0.03 * M, boiler[1] - 3.1 * M),
        0.04 * M,
        shade(IRON, 1.6),
    )
    p.polygon(
        [
            (boiler[0] - 0.22 * M, boiler[1] - 3.1 * M),
            (boiler[0] + 0.22 * M, boiler[1] - 3.1 * M),
            (boiler[0], boiler[1] - 3.35 * M),
        ],
        IRON,
    )
    _steam(p, boiler[0] + 0.1 * M, boiler[1] - 3.3 * M, 4, 0.3)
    pipe = a(0.0, 0.5, 0.95)
    _bar(p, (boiler[0] + 0.3 * M, boiler[1] - 1.0 * M), pipe, 0.07 * M, shade(COPPER, 0.85))
    lit, side = _hall(p, g, (0, long, 0, deep), 0, high, HEARTH, shade(HEARTH, 1.08))
    for face, width in ((lit, long), (side, deep)):
        z = 0.2
        while z < high:
            _rod(p, face, (0, z), (width, z), 0.03, shade(HEARTH, 0.78))
            z += 0.22
    _pane(p, lit, 0.5, 1.0, 0.1, 0.42, (40, 30, 28))
    p.blob(*a(0.62, 0, 0.12), *a(0.88, 0, 0.04), (236, 128, 44))
    cx, cy = a(long / 2, deep / 2, high)
    rx, ry = 0.62 * M, 0.3 * M
    p.ellipse(cx - rx, cy - ry, cx + rx, cy + ry, COPPER)
    p.blob(cx - rx * 0.82, cy - ry * 0.72, cx + rx * 0.82, cy + ry * 0.82, (156, 150, 130))
    for _ in range(9):
        t = rng.uniform(0, 2 * math.pi)
        d = math.sqrt(rng.uniform(0, 0.8))
        px, py = cx + rx * 0.7 * d * math.cos(t), cy + ry * 0.65 * d * math.sin(t)
        p.blob(px - 0.07 * M, py - 0.045 * M, px + 0.07 * M, py + 0.045 * M, COCOON_WHITE)
    _silk_reel(p, g, long + 1.0, 0.5)
    _steam(p, cx, cy, 3, 0.35)


def _silk_reel(p: Painter, f: Frame, u: float, v: float) -> None:
    """A reel for winding silk standing on (u, v): a hexagonal drum of slats 1 m across and
    1 m long, turning on an axle along the ground away from the viewer between two trestles of
    wood, wound round with a broad band of raw silk."""
    r, long, axle = 0.45, 0.9, 1.3
    near, far = Face(f, u, v, True), Face(f, u, v + long, True)
    for d in (-0.45, 0.45):
        _rod(p, far, (d, 0), (0, axle), 0.08, shade(RACK_WOOD, 0.8))
    angles = [math.pi / 3 * i + math.pi / 6 for i in range(6)]
    ring = [(r * math.cos(t), axle + r * math.sin(t)) for t in angles]
    back = [far.at(s, z) for s, z in ring]
    front = [near.at(s, z) for s, z in ring]
    p.polygon(back, shade(RACK_WOOD, 0.7))
    order = sorted(range(6), key=lambda i: math.sin(angles[i] + math.pi / 6))
    band = Face(f, u, v + 0.22, True), Face(f, u, v + long - 0.22, True)
    for i in order:
        j = (i + 1) % 6
        up = math.sin(angles[i] + math.pi / 6)
        left = -math.cos(angles[i] + math.pi / 6)
        wood = shade(RACK_WOOD, 0.9 + 0.2 * up + 0.08 * left)
        p.polygon([front[i], front[j], back[j], back[i]], wood, shade(RACK_WOOD, 0.6))
        tone = shade(COCOON_WHITE, 0.82 + 0.14 * up + 0.06 * left)
        near_band = [band[0].at(s, z) for s, z in (ring[i], ring[j])]
        far_band = [band[1].at(s, z) for s, z in (ring[j], ring[i])]
        p.polygon(near_band + far_band, tone)
    p.polygon(front, (70, 58, 46))
    for i in range(6):
        _bar(p, front[i], front[(i + 1) % 6], 0.08 * M, RACK_WOOD)
        _bar(p, front[i], near.at(0, axle), 0.05 * M, shade(RACK_WOOD, 1.1))
    _bar(p, near.at(0, axle, 0.25), far.at(0, axle, -0.1), 0.07 * M, shade(RACK_WOOD, 0.6))
    for d in (-0.45, 0.45):
        _rod(p, near, (d, 0), (0, axle), 0.08, RACK_WOOD)
    crank = near.at(0, axle, 0.25)
    handle = near.at(0.3, axle - 0.15, 0.25)
    _bar(p, crank, handle, 0.06 * M, IRON)


def _mulberry(
    p: Painter, x: float, y: float, tall: float, rng: random.Random, stripped: float = 0.0
) -> None:
    """A pollarded mulberry `tall` metres high standing on (x, y): a stout grey-brown trunk cut
    back every year to a knuckled head, from which a sheaf of straight young shoots fans up like
    a vase under a broad crown of big bright leaves, dotted with dark fruit; the shoots on its
    left, `stripped` of them, already picked bare for the worms."""
    m = M
    _oval_glaze(
        p,
        x - 0.4 * tall * m,
        y - 0.12 * tall * m,
        x + 0.62 * tall * m,
        y + 0.16 * tall * m,
        CAST,
        0.3,
    )
    head = 0.34 * tall
    hx, hy = x + 0.05 * m, y - head * m
    p.polygon(
        [
            (x - 0.5 * m, y + 0.08 * m),
            (x - 0.26 * m, y - 0.5 * m),
            (hx - 0.3 * m, hy),
            (hx + 0.32 * m, hy),
            (x + 0.3 * m, y - 0.5 * m),
            (x + 0.56 * m, y + 0.1 * m),
        ],
        MULBERRY_BARK,
    )
    p.polygon(
        [
            (x + 0.08 * m, y + 0.12 * m),
            (hx + 0.08 * m, hy),
            (hx + 0.32 * m, hy),
            (x + 0.3 * m, y - 0.5 * m),
            (x + 0.56 * m, y + 0.1 * m),
        ],
        shade(MULBERRY_BARK, 0.74),
    )
    _bar(
        p,
        (x - 0.16 * m, y - 0.1 * m),
        (hx - 0.18 * m, hy + 0.1 * m),
        0.1 * m,
        shade(MULBERRY_BARK, 1.22),
    )
    for _ in range(3):
        ky = y - rng.uniform(0.2, 0.85) * head * m
        p.blob(x - 0.2 * m, ky - 0.07 * m, x + 0.02 * m, ky + 0.07 * m, shade(MULBERRY_BARK, 0.82))
    count = 11
    reach = tall - head
    shoots = []
    for k in range(count):
        t = (k + 0.5) / count
        angle = (t - 0.5) * 1.6 + rng.uniform(-0.06, 0.06)
        length = reach * rng.uniform(0.8, 1.0) * m
        shoots.append((t, (hx + math.sin(angle) * length * 1.05, hy - math.cos(angle) * length)))
    for t, tip in shoots:
        bare = t < stripped
        _bar(
            p,
            (hx, hy),
            tip,
            (0.06 if bare else 0.08) * m,
            shade(MULBERRY_BARK, 1.2 if bare else 1.1),
        )
        if bare and rng.random() < 0.6:
            q = rng.uniform(0.75, 0.95)
            sx, sy = hx + (tip[0] - hx) * q, hy + (tip[1] - hy) * q
            p.blob(sx - 0.14 * m, sy - 0.09 * m, sx + 0.14 * m, sy + 0.09 * m, MULBERRY_LEAVES[1])
    for kx, ky in ((-0.26, 0.02), (0.0, -0.08), (0.26, 0.0)):
        bx, by = hx + kx * m, hy + ky * m
        p.blob(
            bx - 0.22 * m,
            by - 0.18 * m,
            bx + 0.22 * m,
            by + 0.14 * m,
            shade(MULBERRY_BARK, 1.05 - kx),
        )
    rx, ry = 0.54 * tall * m, 0.3 * tall * m
    cx, cy = hx, hy - reach * 0.74 * m
    if stripped > 0:
        cx, rx = cx + rx * stripped * 0.55, rx * (1 - stripped * 0.55)
    low = hy - reach * 0.36 * m
    for side in (-1, 1):
        sx = cx + side * rx * 0.38
        if stripped < 0.3 or side > 0:
            _foliage(p, sx, low, rx * 0.4, ry * 0.5, MULBERRY_LEAVES, 0.4 * m, rng, int(tall * 3))
    for t, tip in shoots:
        if t >= stripped and 0.25 < t < 0.75:
            q = 0.6
            end = (hx + (tip[0] - hx) * q, hy + (tip[1] - hy) * q)
            _bar(p, (hx, hy), end, 0.09 * m, shade(MULBERRY_BARK, 1.18))
    _foliage(
        p, cx, cy, rx, ry, MULBERRY_LEAVES, 0.44 * m, rng, int(tall * 12 * rx / (0.54 * tall * m))
    )
    for _ in range(max(2, int(4 * rx / (0.54 * tall * m)))):
        t = rng.uniform(0, 2 * math.pi)
        d = math.sqrt(rng.uniform(0.15, 0.8))
        fx, fy = cx + rx * 0.85 * d * math.cos(t), cy + ry * 0.8 * d * math.sin(t)
        p.blob(fx - 0.05 * m, fy - 0.07 * m, fx + 0.05 * m, fy + 0.07 * m, MULBERRY_FRUIT)


def _orchard_ladder(p: Painter, foot: Point, top: Point) -> None:
    """A wooden ladder leaning from `foot` on the ground to `top` in a tree."""
    m = M
    wood = (196, 164, 112)
    for dx in (-0.22, 0.22):
        _bar(p, (foot[0] + dx * m, foot[1]), (top[0] + dx * 0.6 * m, top[1]), 0.07 * m, wood)
    n = 7
    for k in range(1, n):
        t = k / n
        a = (foot[0] + (top[0] - foot[0]) * t, foot[1] + (top[1] - foot[1]) * t)
        w = 0.22 * (1 - 0.4 * t)
        _bar(p, (a[0] - w * m, a[1]), (a[0] + w * m, a[1]), 0.05 * m, shade(wood, 0.85))


def _sorting_table(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """A trestle table 2.6 by 1.1 m where the cocoons are sorted, its rimmed top spread with
    them, white and golden."""
    g = Frame(*f.at(u, v))
    long, deep, high = 2.6, 1.1, 0.8
    _cast(p, g, (0, long, 0, deep), high, 0.35)
    back = Face(g, 0, deep - 0.1, True)
    front = Face(g, 0, 0.1, True)
    for face in (back, front):
        for s in (0.15, long - 0.15):
            _rod(p, face, (s - 0.12, 0), (s, high), 0.07, shade(RACK_WOOD, 0.85))
            _rod(p, face, (s + 0.12, 0), (s, high), 0.07, shade(RACK_WOOD, 0.85))
    _hall(p, g, (0, long, 0, deep), high - 0.08, high, shade(RACK_WOOD, 1.1), shade(REED, 0.9))
    a = g.at
    z = high + 0.02
    p.polygon(
        [
            a(0.08, 0.08, z),
            a(long - 0.08, 0.08, z),
            a(long - 0.08, deep - 0.08, z),
            a(0.08, deep - 0.08, z),
        ],
        shade(COCOON_WHITE, 0.86),
    )
    for _ in range(int(long * deep * 26)):
        uu, vv = rng.uniform(0.12, long - 0.12), rng.uniform(0.12, deep - 0.12)
        x, y = a(uu, vv, z + 0.04)
        c = COCOON_GOLD if uu > long * 0.55 else COCOON_WHITE
        c = shade(c, rng.uniform(0.86, 1.06))
        w = 0.08 * M
        p.blob(x - w, y - w * 0.6, x + w, y + w * 0.6, c)
    lit = Face(g, 0, 0, True)
    _pane(p, lit, 0, long, high, high + 0.1, shade(RACK_WOOD, 1.15))
    side = Face(g, long, 0, False)
    _pane(p, side, 0, deep, high, high + 0.1, shade(RACK_WOOD, 1.15))


def silk_farm() -> Sprite:
    """A silk farm in the warm south: a tall magnanerie washed ivory, its rearing floors aired
    through rows of small shuttered windows and louvred vents and a louvred lantern along its
    ridge; an open shed of racks of reed trays where the worms feed on mulberry leaves; baskets
    heaped with white and golden cocoons by its door; a woman reeling silk at a steaming copper
    basin by a little boiler; skeins of raw silk drying on poles; and round it pollarded
    mulberry trees, one with a ladder in it being stripped of its leaves into baskets."""
    rng = random.Random(7)
    p = Painter(56, 48, (28, 34))
    f = Frame(*Frame(0, 0).at(-4.0, -2.5))
    _trodden(
        p,
        f,
        [(4.6, -1.5, 2.0), (2.0, -3.2, 1.6), (7.0, -2.4, 1.6), (-3.4, 1.2, 1.5), (-9.0, -0.6, 1.4)],
        0.55,
    )
    _mulberry(p, *f.at(-12.0, 11.0), 5.6, rng)
    _mulberry(p, *f.at(-1.0, 13.0), 5.4, rng)
    _mulberry(p, *f.at(4.0, 15.0), 5.8, rng)
    _mulberry(p, *f.at(18.5, 3.5), 5.6, rng)
    _rearing_shed(p, f, -15.0, 0.6, rng)
    _magnanerie(p, f, 0.0, 0.0, rng)
    _reeling_basin(p, f, 1.0, -3.8, rng)
    _sorting_table(p, f, 3.9, -2.6, rng)
    for bu, bv, gold in (
        (4.6, -1.0, 0.1),
        (7.4, -1.1, 0.85),
        (8.3, -1.8, 0.15),
        (7.3, -2.6, 0.2),
        (5.0, -4.3, 0.9),
        (6.2, -4.6, 0.1),
    ):
        _cocoon_basket(p, *f.at(bu, bv), 0.5, gold, rng)
    _skein_line(p, f, 10.0, 15.0, -3.2, rng)
    _skein_line(p, f, 10.6, 15.6, -4.9, rng)
    x, y = f.at(-9.0, -6.0)
    _mulberry(p, x, y, 5.6, rng, stripped=0.4)
    _orchard_ladder(p, (x - 1.5 * M, y + 0.3 * M), (x - 0.5 * M, y - 3.0 * M))
    _leaf_picker(p, x - 0.95 * M, y - 1.4 * M)
    for bu, bv in ((-7.0, -7.4), (-6.2, -6.8)):
        _leaf_basket(p, *f.at(bu, bv), rng)
    _mulberry(p, *f.at(15.5, -2.0), 5.4, rng)
    return p.sprite()
