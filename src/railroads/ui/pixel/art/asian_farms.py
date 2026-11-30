"""Farmsteads of Asia at the head of their fields and gardens (railroads.ui.building_spots), their
wings along the edges of the hex (railroads.ui.pixel.art.yards), built like models on a layout
and measured in metres by the house (parts.METRE): a rice farm with its thatched house, white
storehouse and drying racks, a soybean farm of grey brick round a yard closed on three sides by
its ox shed, and a tea estate with its withering loft."""

import math
import random

from railroads.ui.pixel.art.estates import CAST, _end_on_roof, _worn
from railroads.ui.pixel.art.farms import _floored
from railroads.ui.pixel.art.furs_and_cocoa import _cast, _gable_roof, _oval_glaze
from railroads.ui.pixel.art.homes import (
    Face,
    Frame,
    Wall,
    _boarding,
    _hall,
    _ledge,
    _pane,
    _rod,
    _shadow,
)
from railroads.ui.pixel.art.homesteads import _thatch, _wheel
from railroads.ui.pixel.art.painter import RGB, Painter, Sprite, shade
from railroads.ui.pixel.art.parts import BEAST, METRE, _bar, _turned
from railroads.ui.pixel.art.yards import (
    LEFT_WING,
    RIGHT_WING,
    SIDE_WING,
    SITE,
    by_left,
    by_right,
    clear_of,
    left_wing,
    right_wing,
    standing,
    yard,
)

M = METRE

PLASTER: RGB = (236, 228, 208)
DARK_TIMBER: RGB = (64, 48, 38)
MINKA_THATCH: RGB = (156, 132, 92)
KURA_WHITE: RGB = (242, 240, 234)
KAWARA: RGB = (64, 68, 76)
SHOJI: RGB = (232, 224, 196)
RICE_SHEAF: RGB = (210, 182, 96)
RICE_STRAW: RGB = (196, 170, 104)


def _minka(p: Painter, f: Frame, u: float, v: float, rng: random.Random, turn: float = 0.0) -> None:
    """The farmhouse 6 by 10 m: walls of plaster framed in dark timber over boarded skirts,
    sliding doors and paper screens turned to the yard behind a low wooden veranda, under a
    tall, thick roof of grey-gold thatch with a dark ridge."""
    long, deep, high, rise = 6.0, 10.0, 3.2, 4.2
    g = Frame(*f.at(u, v), f.turn + turn)
    _cast(p, g, (0, long, 0, deep), high + rise * 0.6)
    gable, front = _hall(p, g, (0, long, 0, deep), 0, high, PLASTER)
    for face, width in ((gable, long), (front, deep)):
        _pane(p, face, 0, width, 0, 0.9, shade(DARK_TIMBER, 1.6))
        _boarding(p, Wall(face, width, 0.9), 0.05, 0.9, shade(DARK_TIMBER, 1.6), rng)
        for z in (0.9, high - 0.15):
            _rod(p, face, (0, z), (width, z), 0.14, DARK_TIMBER)
        s = 0.06
        while s < width:
            _rod(p, face, (s, 0), (s, high), 0.14, DARK_TIMBER)
            s += 1.8 if face is front else 2.0
    for s0, s1 in ((1.9, 5.4), (5.6, 8.9)):
        _pane(p, front, s0, s1, 0.5, 2.5, SHOJI)
        k = s0 + 0.29
        while k < s1:
            _rod(p, front, (k, 0.5), (k, 2.5), 0.04, shade(SHOJI, 0.7))
            k += 0.29
        for z in (1.0, 1.5, 2.0):
            _rod(p, front, (s0, z), (s1, z), 0.04, shade(SHOJI, 0.7))
    _pane(p, front, 0.4, 1.6, 0.0, 2.4, (54, 44, 38))
    _hall(p, g, (long, long + 1.0, 1.8, deep - 0.6), 0, 0.5, (150, 120, 84), (176, 146, 104))
    for s in (2.0, 5.5, 9.2):
        x, y = Face(g, long + 0.9, 0, False).at(s, 0)
        _bar(p, (x, y), (x, y - 0.5 * M), 0.1 * M, DARK_TIMBER)
    _pane(p, gable, long / 2 - 0.6, long / 2 + 0.6, 1.1, 2.2, SHOJI)
    roof = _end_on_roof(
        p,
        g,
        long,
        deep,
        high,
        rise,
        MINKA_THATCH,
        "none",
        PLASTER,
        rng,
        eave=1.0,
        verge=0.6,
        board=shade(MINKA_THATCH, 0.6),
    )
    near = roof.planes[0]
    _thatch(p, g, near, MINKA_THATCH, rng)
    (a0, b0), (a1, _) = near.top[0], near.top[-1]
    _bar(p, g.spot(near.spot(a0 + 0.2, b0)), g.spot(near.spot(a1 - 0.2, b0)), 0.6 * M, (46, 40, 36))
    for k in range(7):
        a = a0 + 0.8 + (a1 - a0 - 1.6) * k / 6
        x, y = g.spot(near.spot(a, b0))
        _bar(p, (x - 0.3 * M, y + 0.1 * M), (x + 0.25 * M, y - 0.5 * M), 0.08 * M, (70, 58, 46))
    _shadow(p, front, 0, deep, high - 0.6, high, 0.32)


def _namako(p: Painter, face: Face, width: float, high: float) -> None:
    """A skirt of square black tiles set on edge with their white plaster joints in a lattice,
    up `high` along the foot of a storehouse wall."""
    _pane(p, face, 0, width, 0, high, (52, 54, 60))
    step = 0.5
    c = -high
    while c < width + high:
        for sign in (1, -1):
            if sign > 0:
                z0, z1 = max(0.0, -c), min(high, width - c)
            else:
                z0, z1 = max(0.0, c - width), min(high, c)
            if z1 > z0:
                _rod(p, face, (c + sign * z0, z0), (c + sign * z1, z1), 0.07, (236, 234, 226))
        c += step


def _kura(p: Painter, f: Frame, u: float, v: float, rng: random.Random, turn: float = 0.0) -> None:
    """The storehouse 8 by 5 m where the rice is kept: thick walls of white plaster over a skirt
    of black tiles latticed in white, two small windows behind heavy plastered shutters, a door
    turned to the yard, and a heavy roof of dark kawara tiles with a deep ridge and its end
    tiles curled up."""
    long, deep, high, rise = 8.0, 5.0, 5.6, 2.2
    g = Frame(*f.at(u, v), f.turn + turn)
    _cast(p, g, (0, long, 0, deep), high + rise * 0.6)
    lit, side = _hall(p, g, (0, long, 0, deep), 0, high, KURA_WHITE)
    for face, width in ((lit, long), (side, deep)):
        _namako(p, face, width, 1.5)
        _pane(p, face, 0, width, high - 0.35, high, KURA_WHITE, k=0.9)
    _pane(p, lit, 3.3, 4.7, 0.0, 2.4, (58, 50, 46))
    _pane(p, lit, 3.15, 3.35, 0.0, 2.6, KURA_WHITE, k=0.92)
    _pane(p, lit, 4.65, 4.85, 0.0, 2.6, KURA_WHITE, k=0.92)
    for s in (1.6, 6.4):
        _pane(p, lit, s - 0.4, s + 0.4, 3.4, 4.2, (40, 38, 40))
        _pane(p, lit, s + 0.4, s + 0.85, 3.35, 4.25, KURA_WHITE, 0.08, 0.95)
    _pane(p, side, deep / 2 - 0.4, deep / 2 + 0.4, 3.4, 4.2, (40, 38, 40))
    roof = _gable_roof(
        p,
        g,
        long,
        deep,
        high,
        rise,
        KAWARA,
        "pantile",
        KURA_WHITE,
        rng,
        eave=0.5,
        verge=0.35,
        board=shade(KAWARA, 0.8),
    )
    front = roof.planes[0]
    (a0, b0), (a1, _) = front.top[0], front.top[-1]
    top0, top1 = g.spot(front.spot(a0, b0)), g.spot(front.spot(a1, b0))
    _bar(
        p, (top0[0], top0[1] - 0.25 * M), (top1[0], top1[1] - 0.25 * M), 0.6 * M, shade(KAWARA, 0.8)
    )
    _bar(
        p,
        (top0[0], top0[1] - 0.45 * M),
        (top1[0], top1[1] - 0.45 * M),
        0.18 * M,
        shade(KAWARA, 1.3),
    )
    for end in (top0, top1):
        p.polygon(
            [
                (end[0] - 0.4 * M, end[1] - 0.1 * M),
                (end[0], end[1] - 1.1 * M),
                (end[0] + 0.4 * M, end[1] - 0.1 * M),
            ],
            shade(KAWARA, 0.9),
        )
    _shadow(p, lit, 0, long, high - 0.5, high, 0.3)


def _hasa(p: Painter, f: Frame, u: float, v: float, long: float, rng: random.Random) -> None:
    """A hasa rack: poles 3 m high along u from (u, v) with three rails across them, hung end
    to end with sheaves of rice split over each rail to dry, their golden ears hanging down."""
    g = f.moved(u, v)
    face = Face(g, 0, 0, True)
    pole = (120, 100, 72)
    s = 0.0
    while s <= long + 0.01:
        _rod(p, face, (s, 0), (s, 3.2), 0.12, pole)
        s += long / 3
    for z in (2.9, 2.1, 1.3):
        _rod(p, face, (-0.2, z), (long + 0.2, z), 0.07, shade(pole, 1.1))
        k = 0.1
        while k < long:
            tone = rng.uniform(0.86, 1.1)
            a = face.at
            p.polygon(
                [a(k, z + 0.05), a(k + 0.32, z + 0.05), a(k + 0.36, z - 0.7), a(k - 0.04, z - 0.7)],
                face.tone(shade(RICE_SHEAF, tone)),
            )
            _rod(
                p,
                face,
                (k + 0.16, z - 0.15),
                (k + 0.16, z - 0.7),
                0.05,
                shade(RICE_SHEAF, tone * 0.78),
            )
            k += 0.34


def _straw_stack(p: Painter, f: Frame, u: float, v: float) -> None:
    """A stack of threshed rice straw built round a pole into a cone 2.8 m high, a topknot of
    straw tied at its peak."""
    x, y = f.at(u, v)
    r = 1.2 * M
    _oval_glaze(p, x - r, y - r * 0.35, x + r * 1.6, y + r * 0.6, CAST, 0.25)
    _turned(p, x, y, [(0, r), (1.4 * M, r * 0.8), (2.6 * M, 0.2 * M)], RICE_STRAW)
    for k in range(9):
        t = math.pi * (0.06 + 0.88 * k / 8)
        p.line(
            [(x + r * math.cos(t), y + r * 0.5 * math.sin(t)), (x, y - 2.6 * M)],
            shade(RICE_STRAW, 0.8 if k % 2 else 1.1),
        )
    p.line([(x, y - 2.6 * M), (x + 0.1 * M, y - 3.2 * M)], (110, 92, 66))
    p.blob(x - 0.25 * M, y - 3.0 * M, x + 0.2 * M, y - 2.6 * M, shade(RICE_STRAW, 0.9))


def _rice_bales(p: Painter, f: Frame, spots: list[tuple[float, float]]) -> None:
    """Bales of hulled rice in straw tawara, round-ended and bound with straw rope, lying
    stacked by the storehouse door."""
    for u, v in sorted(spots, key=lambda s: s[0] - s[1]):
        x0, y0 = f.at(u, v, 0.3)
        x1, y1 = f.at(u + 0.9, v, 0.3)
        h = 0.3 * M
        p.polygon(
            [
                (x0, y0 - h),
                (x1, y1 - h),
                (x1 + 0.1 * M, y1),
                (x1, y1 + h),
                (x0, y0 + h),
                (x0 - 0.1 * M, y0),
            ],
            RICE_STRAW,
            shade(RICE_STRAW, 0.6),
        )
        for t in (0.15, 0.5, 0.85):
            mx, my = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            p.line([(mx, my - h), (mx, my + h)], shade(RICE_STRAW, 0.6))
        p.ellipse(x1 - 0.12 * M, y1 - h, x1 + 0.14 * M, y1 + h, shade(RICE_STRAW, 0.85))


def _rice_farmer(p: Painter, x: float, y: float) -> None:
    """A farmer bent over the young rice with a hoe, standing ankle deep in the paddy at (x, y),
    drawn at twice his size so he reads at a glance (parts.BEAST): trousers rolled up to the
    knee, an indigo jacket, and a wide conical hat of straw shading his face."""
    b = BEAST * 0.9
    water = (120, 160, 176)
    p.blob(x - 0.7 * b, y - 0.12 * b, x + 0.9 * b, y + 0.18 * b, shade(water, 1.15))
    p.line([(x - 0.6 * b, y + 0.05 * b), (x + 0.75 * b, y + 0.02 * b)], shade(water, 1.45))
    skin, indigo, trousers = (196, 150, 110), (52, 66, 104), (44, 46, 56)
    for dx in (-0.18, 0.2):
        _bar(p, (x + dx * b, y), (x + dx * b + 0.05 * b, y - 0.45 * b), 0.14 * b, skin)
        _bar(
            p,
            (x + dx * b + 0.05 * b, y - 0.45 * b),
            (x + 0.05 * b, y - 0.95 * b),
            0.2 * b,
            trousers,
        )
    hip = (x + 0.05 * b, y - 0.95 * b)
    shoulder = (x - 0.45 * b, y - 1.45 * b)
    _bar(p, hip, shoulder, 0.42 * b, indigo)
    _bar(
        p,
        (hip[0] - 0.05 * b, hip[1] - 0.05 * b),
        (shoulder[0] + 0.02 * b, shoulder[1] - 0.05 * b),
        0.14 * b,
        shade(indigo, 1.3),
    )
    hands = (x - 0.85 * b, y - 0.95 * b)
    _bar(p, shoulder, hands, 0.13 * b, indigo)
    _bar(p, (x - 0.2 * b, y - 1.95 * b), (x - 1.5 * b, y - 0.05 * b), 0.07 * b, (150, 118, 80))
    p.polygon(
        [
            (x - 1.65 * b, y - 0.02 * b),
            (x - 1.3 * b, y - 0.1 * b),
            (x - 1.32 * b, y + 0.12 * b),
            (x - 1.62 * b, y + 0.16 * b),
        ],
        (110, 108, 104),
    )
    head = (shoulder[0] - 0.18 * b, shoulder[1] - 0.1 * b)
    p.blob(head[0] - 0.14 * b, head[1] - 0.14 * b, head[0] + 0.14 * b, head[1] + 0.12 * b, skin)
    straw, rim = (222, 196, 132), (176, 148, 92)
    hx, hy = head[0] + 0.02 * b, head[1] - 0.12 * b
    p.ellipse(hx - 0.62 * b, hy - 0.16 * b, hx + 0.62 * b, hy + 0.16 * b, rim)
    p.polygon(
        [(hx - 0.62 * b, hy), (hx + 0.02 * b, hy - 0.5 * b), (hx + 0.62 * b, hy)],
        straw,
        shade(straw, 0.7),
    )
    p.polygon(
        [(hx + 0.02 * b, hy - 0.5 * b), (hx + 0.62 * b, hy), (hx + 0.1 * b, hy + 0.06 * b)],
        shade(straw, 0.82),
    )
    p.line([(hx - 0.3 * b, hy - 0.22 * b), (hx + 0.3 * b, hy - 0.22 * b)], shade(straw, 0.75))


def rice_farm() -> Sprite:
    """A rice farm round a yard open to its paddies: in the corner the farmhouse under a tall,
    thick roof of thatch with a dark ridge, plaster framed in dark timber and paper screens
    behind a wooden veranda; along the other edge the white storehouse over its skirt of black tiles
    latticed in white, under dark tiles; in the yard racks hung with sheaves of rice drying, a
    cone of straw and bales of rice by the storehouse door, and out in front a farmer in a wide
    straw hat bent over the young rice with his hoe."""
    rng = random.Random(1868)
    p = Painter(64, 56, (32, 40))
    f = SITE
    trodden = ((-2, 8), (3, 9.5), (8.5, 11.5), (6, 15.3), (1, 15.3), (-3, 11.5))
    _worn(p, [yard(x, y) for x, y in trodden], 61)
    _straw_stack(p, f, *yard(4.2, 4.4))
    _minka(p, f, *left_wing(10.0), rng, LEFT_WING)
    _kura(p, f, *right_wing(5.0, clear_of(6.0) + 1.0), rng, RIGHT_WING)
    _hasa(p, standing(by_left(13.5, 2.5), RIGHT_WING), 0, 0, 4.5, rng)
    _rice_bales(p, f, [by_right(a, i) for a, i in ((10.0, 6.0), (11.0, 6.0), (10.5, 6.8))])
    _hasa(p, standing(yard(-3.5, 11.8), RIGHT_WING), 0, 0, 5.0, rng)
    _rice_farmer(p, *f.at(*yard(-0.6, 19.3)))
    return p.sprite()


GREY_BRICK: RGB = (138, 140, 142)
GREY_TILE: RGB = (92, 96, 102)
LATTICE_RED: RGB = (150, 54, 44)
PAPER: RGB = (236, 228, 204)
SOYBEAN: RGB = (214, 190, 120)
SOY_HAULM: RGB = (176, 150, 88)
REED_MAT: RGB = (190, 168, 116)
CLAY_FLOOR: RGB = (176, 156, 120)


def _brick_house(
    p: Painter, f: Frame, u: float, v: float, rng: random.Random, turn: float = 0.0
) -> None:
    """The farmhouse 5.5 by 11 m of grey brick under a roof of grey tiles with its ridge raised
    at both ends, its front turned to the yard all lattice windows of paper in red frames and a
    red door, and beside its gable the tall chimney of grey brick standing on its own."""
    long, deep, high, rise = 5.5, 11.0, 3.2, 2.2
    g = Frame(*f.at(u, v), f.turn + turn)
    _cast(p, g, (0, long, 0, deep), high + rise * 0.6)
    _hall(
        p,
        g,
        (long / 2 - 0.5, long / 2 + 0.5, -2.2, -1.2),
        0,
        high + rise + 2.0,
        GREY_BRICK,
        shade(GREY_BRICK, 0.6),
    )
    stack = Face(g, long / 2 - 0.5, -2.2, True)
    z = 0.3
    while z < high + rise + 2.0:
        _rod(p, stack, (0, z), (1.0, z), 0.03, shade(GREY_BRICK, 0.75))
        z += 0.3
    gable, front = _hall(p, g, (0, long, 0, deep), 0, high, GREY_BRICK)
    for face, width in ((gable, long), (front, deep)):
        z = 0.15
        while z < high:
            _rod(p, face, (0, z), (width, z), 0.025, shade(GREY_BRICK, 0.8))
            z += 0.15
        _pane(p, face, 0, width, 0, 0.5, shade(GREY_BRICK, 0.85))
    for s0, s1 in ((0.8, 4.4), (6.6, 10.2)):
        _pane(p, front, s0, s1, 0.9, 2.7, LATTICE_RED)
        _pane(p, front, s0 + 0.1, s1 - 0.1, 1.0, 2.6, PAPER)
        k = s0 + 0.3
        while k < s1 - 0.1:
            _rod(p, front, (k, 1.0), (k, 2.6), 0.04, LATTICE_RED)
            k += 0.3
        for zz in (1.4, 1.8, 2.2):
            _rod(p, front, (s0 + 0.1, zz), (s1 - 0.1, zz), 0.04, LATTICE_RED)
    _pane(p, front, 4.9, 6.1, 0.0, 2.5, LATTICE_RED)
    _pane(p, front, 5.0, 6.0, 0.0, 2.4, shade(LATTICE_RED, 0.7))
    _rod(p, front, (5.5, 0.0), (5.5, 2.4), 0.04, shade(LATTICE_RED, 0.5))
    roof = _end_on_roof(
        p,
        g,
        long,
        deep,
        high,
        rise,
        GREY_TILE,
        "pantile",
        GREY_BRICK,
        rng,
        eave=0.45,
        verge=0.3,
        board=shade(GREY_TILE, 0.8),
    )
    near = roof.planes[0]
    (a0, b0), (a1, _) = near.top[0], near.top[-1]
    top0, top1 = g.spot(near.spot(a0, b0)), g.spot(near.spot(a1, b0))
    _bar(
        p,
        (top0[0], top0[1] - 0.2 * M),
        (top1[0], top1[1] - 0.2 * M),
        0.45 * M,
        shade(GREY_TILE, 0.85),
    )
    for end in (top0, top1):
        p.polygon(
            [
                (end[0] - 0.35 * M, end[1] - 0.1 * M),
                (end[0] + 0.1 * M, end[1] - 1.0 * M),
                (end[0] + 0.35 * M, end[1] - 0.1 * M),
            ],
            shade(GREY_TILE, 0.9),
        )
    _shadow(p, front, 0, deep, high - 0.4, high, 0.28)


def _bean_shed(
    p: Painter, f: Frame, u: float, v: float, rng: random.Random, turn: float = 0.0
) -> None:
    """The open shed 9 by 5 m on wooden posts under grey tiles, a back wall of grey brick, where
    the threshed beans are sacked and stored, its floor stacked with sacks."""
    long, deep, high, rise = 9.0, 5.0, 3.4, 1.8
    g = Frame(*f.at(u, v), f.turn + turn)
    _cast(p, g, (0, long, 0, deep), high + rise * 0.6)
    back = Face(g, 0, deep, True)
    _pane(p, back, 0, long, 0, high, shade(GREY_BRICK, 0.85))
    _shadow(p, back, 0, long, 0, high, 0.4)
    _hall(p, g, (long - 0.4, long, 0, deep), 0, high, GREY_BRICK)
    for k in range(14):
        su, sv = 0.6 + 0.55 * (k % 7), 1.4 + 1.2 * (k // 7)
        x0, y0 = g.at(su, sv, 0.3 + 0.35 * (k % 2))
        x1, y1 = g.at(su + 0.5, sv, 0.3 + 0.35 * (k % 2))
        p.polygon(
            [(x0, y0 - 0.3 * M), (x1, y1 - 0.3 * M), (x1, y1 + 0.3 * M), (x0, y0 + 0.3 * M)],
            shade(REED_MAT, 1.05),
            shade(REED_MAT, 0.6),
        )
    lit = Face(g, 0, 0, True)
    for s in (0.15, long / 3, 2 * long / 3):
        _rod(p, lit, (s, 0), (s, high), 0.2, (110, 84, 58))
    _rod(p, lit, (0, high - 0.15), (long, high - 0.15), 0.2, (110, 84, 58))
    _gable_roof(
        p,
        g,
        long,
        deep,
        high,
        rise,
        GREY_TILE,
        "pantile",
        GREY_BRICK,
        rng,
        eave=0.45,
        verge=0.3,
        board=shade(GREY_TILE, 0.8),
    )


def _threshing_floor(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """The threshing floor, a square of clay beaten smooth and hard, the bean haulms spread over
    it, and the stone roller in its wooden frame that is drawn over them to shell the beans."""
    g = f.moved(u, v)
    size = 5.0
    a = g.at
    _floored(p, [a(0, 0), a(size, 0), a(size, size), a(0, size)], "earth", seed=67)
    for _ in range(160):
        x, y = a(rng.uniform(0.3, size - 0.3), rng.uniform(0.3, size - 0.3))
        dx = rng.uniform(-0.25, 0.25) * M
        p.line([(x, y), (x + dx, y - 0.1 * M)], shade(SOY_HAULM, rng.uniform(0.8, 1.15)))
    for _ in range(90):
        x, y = a(rng.uniform(0.5, size - 0.5), rng.uniform(0.5, size - 0.5))
        r = 0.05 * M
        p.blob(x - r, y - r * 0.7, x + r, y + r * 0.7, SOYBEAN)
    rx, ry = a(2.6, 1.6)
    r = 0.42 * M
    _turned(p, rx - 0.6 * M, ry - 0.3 * M, [(0, r), (0.2 * M, r)], (160, 156, 150))
    _bar(p, a(1.6, 1.2, 0.42), a(3.6, 2.0, 0.42), 0.84 * M, (160, 156, 150))
    _bar(p, a(1.6, 1.2, 0.6), a(3.6, 2.0, 0.6), 0.2 * M, shade((160, 156, 150), 1.2))
    for dv in (0.7, 2.5):
        _bar(p, a(1.4, dv - 0.4, 0.42), a(3.8, dv + 0.4, 0.42), 0.08 * M, (110, 84, 58))
    _bar(p, a(3.8, 1.6, 0.42), a(5.6, 1.0, 0.6), 0.08 * M, (110, 84, 58))


def _grain_bin(p: Painter, f: Frame, u: float, v: float) -> None:
    """A round bin of woven reed matting 2 m across and as high, filled with beans, under a cone
    of thatch."""
    x, y = f.at(u, v)
    r = 1.0 * M
    _oval_glaze(p, x - r, y - r * 0.4, x + r * 1.6, y + r * 0.6, CAST, 0.25)
    _turned(p, x, y, [(0, r * 0.95), (2.0 * M, r)], REED_MAT)
    for h in (0.5, 1.0, 1.5):
        pts = [
            (x + r * 0.98 * math.cos(t), y - h * M + r * 0.49 * math.sin(t))
            for t in [math.pi * k / 8 for k in range(9)]
        ]
        p.line(pts, shade(REED_MAT, 0.7))
    _turned(p, x, y - 2.0 * M, [(0, r * 1.15), (1.1 * M, 0.1 * M)], shade(MINKA_THATCH, 1.05))


SORGHUM_THATCH: RGB = (172, 146, 98)


def _ox_shed(
    p: Painter, f: Frame, u: float, v: float, rng: random.Random, turn: float = 0.0
) -> None:
    """The ox shed 6 by 4.5 m, its gable end turned to the field: low walls of grey brick under
    a steep roof of sorghum stalks thatched thick, its gable plastered with clay round a wide
    doorway with a plank half door and the manger dark behind it, and sorghum stalks stood up
    against its gable for fodder."""
    long, deep, high, rise = 6.0, 4.5, 2.4, 2.6
    g = Frame(*f.at(u, v), f.turn + turn)
    _cast(p, g, (0, long, 0, deep), high + rise * 0.6)
    lit, gable = _hall(p, g, (0, long, 0, deep), 0, high, GREY_BRICK)
    for face, width in ((lit, long), (gable, deep)):
        z = 0.15
        while z < high:
            _rod(p, face, (0, z), (width, z), 0.025, shade(GREY_BRICK, 0.8))
            z += 0.15
        _pane(p, face, 0, width, 0, 0.4, shade(GREY_BRICK, 0.85))
    door = 2.6
    _pane(p, gable, door - 1.0, door + 1.0, 0, 2.1, (40, 34, 30))
    _pane(p, gable, door - 0.95, door + 0.95, 0, 1.0, (124, 94, 64))
    for s in (door - 0.5, door, door + 0.5):
        _rod(p, gable, (s, 0.02), (s, 0.98), 0.03, (92, 70, 48))
    _rod(p, gable, (door - 0.95, 0.5), (door + 0.95, 0.5), 0.05, (92, 70, 48))
    _pane(p, gable, door - 0.8, door + 0.8, 1.1, 1.35, (96, 78, 56))
    roof = _gable_roof(
        p,
        g,
        long,
        deep,
        high,
        rise,
        SORGHUM_THATCH,
        "none",
        CLAY_FLOOR,
        rng,
        eave=0.6,
        verge=0.4,
        board=shade(SORGHUM_THATCH, 0.6),
    )
    _thatch(p, g, roof.planes[1], SORGHUM_THATCH, rng)
    _thatch(p, g, roof.planes[0], SORGHUM_THATCH, rng)
    for k in range(9):
        s = 0.3 + 0.12 * k
        x0, y0 = gable.at(s, 0, 0.25)
        x1, y1 = gable.at(s + 0.25, 2.1 - 0.1 * (k % 3), 0.05)
        _bar(p, (x0, y0), (x1, y1), 0.1 * M, shade(SORGHUM_THATCH, 0.8 + 0.06 * (k % 4)))
        p.blob(x1 - 0.15 * M, y1 - 0.4 * M, x1 + 0.2 * M, y1, (150, 70, 52))


def soy_farm() -> Sprite:
    """A soybean farm round a yard closed on three sides, open to its field: along one edge the
    farmhouse of grey brick under grey tiles, its front all paper lattice in red frames, its
    tall chimney standing on its own beside it, and round bins of woven reed full of beans
    beyond it; in the corner the open shed stacked with sacks of beans, and from its end the ox
    shed running down to the field with its gable to it; in the yard the threshing floor of
    beaten clay spread with bean haulms under the stone roller."""
    rng = random.Random(1890)
    p = Painter(64, 56, (32, 40))
    f = SITE
    _bean_shed(p, f, *right_wing(5.0), rng, RIGHT_WING)
    _brick_house(p, f, *left_wing(11.0, clear_of(5.0) + 1.0), rng, LEFT_WING)
    _threshing_floor(p, standing(yard(-2.5, 9.5), RIGHT_WING), 0, 0, rng)
    _ox_shed(p, standing(yard(5.3, 8.9), SIDE_WING), 0, 0, rng)
    _grain_bin(p, f, *by_left(21.5, 2.0))
    _grain_bin(p, f, *by_left(21.0, 4.6))
    return p.sprite()


FACTORY_RED_IRON: RGB = (140, 70, 56)
FACTORY_BRICK: RGB = (170, 92, 66)
LOUVRE: RGB = (176, 150, 112)
TEA_LEAF: RGB = (86, 140, 62)
DOKO: RGB = (176, 140, 88)
THATCH_SHED: RGB = (170, 144, 96)


def _tea_factory(
    p: Painter, f: Frame, u: float, v: float, rng: random.Random, turn: float = 0.0
) -> None:
    """The tea factory 11 by 7 m: a ground floor of red brick where the leaf is rolled and
    fired, two withering lofts above it walled all round with timber louvres to let the air
    through the green leaf spread on racks inside, under a roof of red-painted iron with a
    ventilator along its ridge, and the tall brick chimney of its drier at its end."""
    long, deep, high, rise = 11.0, 7.0, 8.4, 2.4
    g = Frame(*f.at(u, v), f.turn + turn)
    _cast(p, g, (0, long, 0, deep), high + rise * 0.6)
    lit, side = _hall(p, g, (0, long, 0, deep), 0, high, LOUVRE)
    for face, width in ((lit, long), (side, deep)):
        _pane(p, face, 0, width, 0, 3.0, FACTORY_BRICK)
        z = 0.3
        while z < 3.0:
            _rod(p, face, (0, z), (width, z), 0.025, shade(FACTORY_BRICK, 0.8))
            z += 0.3
        for z0 in (3.2, 5.9):
            _pane(p, face, 0.2, width - 0.2, z0, z0 + 2.3, shade(LOUVRE, 0.55))
            z = z0 + 0.12
            while z < z0 + 2.3:
                _rod(p, face, (0.2, z), (width - 0.2, z), 0.09, LOUVRE)
                z += 0.22
            s = 0.2
            while s < width:
                _rod(p, face, (s, z0), (s, z0 + 2.3), 0.12, shade(LOUVRE, 0.75))
                s += 1.8
        _ledge(p, face, 0, width, 3.1, 0.15, 0.15, shade(LOUVRE, 0.8))
        _ledge(p, face, 0, width, 5.8, 0.15, 0.15, shade(LOUVRE, 0.8))
    for s in (2.0, 9.0):
        _pane(p, lit, s - 0.5, s + 0.5, 0.9, 2.2, (44, 38, 34))
    _pane(p, lit, 4.8, 6.4, 0.0, 2.5, (44, 38, 34))
    _gable_roof(
        p,
        g,
        long,
        deep,
        high,
        rise,
        FACTORY_RED_IRON,
        "seam",
        LOUVRE,
        rng,
        eave=0.5,
        verge=0.3,
    )
    zt = high + rise
    _hall(
        p,
        g,
        (1.0, long - 1.0, deep / 2 - 0.5, deep / 2 + 0.5),
        zt - 0.3,
        zt + 0.5,
        LOUVRE,
        FACTORY_RED_IRON,
    )
    vent = Face(g, 1.0, deep / 2 - 0.5, True)
    for z in (zt - 0.15, zt + 0.1, zt + 0.35):
        _rod(p, vent, (0, z), (long - 2.0, z), 0.06, shade(LOUVRE, 0.55))
    _hall(
        p,
        g,
        (long + 0.5, long + 1.7, 2.6, 3.8),
        0,
        high + rise + 3.0,
        FACTORY_BRICK,
        shade(FACTORY_BRICK, 0.6),
    )
    for k in range(5):
        t = k / 4
        cx, cy = g.at(long + 1.1, 3.2, high + rise + 3.4 + 2.0 * t)
        cx += 1.4 * M * t**1.3
        rr = (0.4 + 0.45 * t) * M
        p.glaze(
            [
                (cx + rr * math.cos(a), cy + rr * 0.7 * math.sin(a))
                for a in [2 * math.pi * i / 10 for i in range(10)]
            ],
            (200, 200, 204),
            0.45 * (1 - t) + 0.1,
        )
    _shadow(p, lit, 0, long, high - 0.5, high, 0.28)


def _weighing_shed(
    p: Painter, f: Frame, u: float, v: float, rng: random.Random, turn: float = 0.0
) -> None:
    """The leaf shed 5 by 8 m, open on wooden posts under a roof of thatch, where the pickers
    bring their baskets to be weighed: a beam scale hung from its tie beam with a basket of
    green leaf on its hook and baskets waiting along its floor."""
    long, deep, high, rise = 5.0, 8.0, 3.0, 2.2
    g = Frame(*f.at(u, v), f.turn + turn)
    _cast(p, g, (0, long, 0, deep), high + rise * 0.6)
    for sv in (0.2, deep / 2, deep - 0.2):
        for su in (0.2, long - 0.2):
            x, y = g.at(su, sv)
            _bar(p, (x, y), g.at(su, sv, high), 0.16 * M, (104, 80, 56))
    _bar(
        p,
        g.at(long - 0.2, 0.2, high - 0.1),
        g.at(long - 0.2, deep - 0.2, high - 0.1),
        0.18 * M,
        (104, 80, 56),
    )
    for k in range(6):
        x, y = g.at(1.2 + 0.5 * (k % 2), 1.0 + 1.1 * k)
        _doko(p, x, y, rng)
    sx, sy = g.at(long - 0.6, deep / 2, high - 0.2)
    _bar(p, (sx, sy), (sx, sy + 0.8 * M), 0.03 * M, (70, 66, 60))
    _bar(p, (sx - 0.8 * M, sy + 0.85 * M), (sx + 0.6 * M, sy + 0.75 * M), 0.06 * M, (70, 66, 60))
    _doko(p, sx + 0.5 * M, sy + 2.0 * M, rng)
    roof = _end_on_roof(
        p,
        g,
        long,
        deep,
        high,
        rise,
        THATCH_SHED,
        "none",
        THATCH_SHED,
        rng,
        eave=0.6,
        verge=0.4,
        board=shade(THATCH_SHED, 0.6),
    )
    _thatch(p, g, roof.planes[0], THATCH_SHED, rng)


def _doko(p: Painter, x: float, y: float, rng: random.Random) -> None:
    """A doko, the picker's tall conical basket carried on the back from a band round the brow,
    heaped with green tea leaf."""
    w, h = 0.38 * M, 0.9 * M
    p.polygon(
        [(x - 0.12 * M, y), (x + 0.12 * M, y), (x + w, y - h), (x - w, y - h)],
        DOKO,
        shade(DOKO, 0.6),
    )
    for t in (0.35, 0.7):
        p.line(
            [
                (x - 0.12 * M - (w - 0.12 * M) * t, y - h * t),
                (x + 0.12 * M + (w - 0.12 * M) * t, y - h * t),
            ],
            shade(DOKO, 0.7),
        )
    p.blob(
        x - w * 0.9,
        y - h - 0.25 * M,
        x + w * 0.9,
        y - h + 0.1 * M,
        shade(TEA_LEAF, rng.uniform(0.9, 1.1)),
    )


def _leaf_cart(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """A bullock cart with a woven hood of matting, loaded with sacks of green leaf for the
    factory, its pole resting on the ground."""
    g = f.moved(u, v)
    long, wide = 2.8, 1.5
    _cast(p, g, (0, long, 0, wide), 2.0, 0.2)
    lit, _ = _hall(p, g, (0, long, 0, wide), 0.75, 0.95, (128, 96, 66), (150, 120, 84))
    for k in range(5):
        x, y = g.at(0.3 + 0.5 * k, wide / 2, 1.25)
        p.blob(
            x - 0.3 * M,
            y - 0.3 * M,
            x + 0.3 * M,
            y + 0.25 * M,
            shade(TEA_LEAF, rng.uniform(0.85, 1.1)),
        )
    hood = [g.at(0.4, 0, 0.95), g.at(0.4, 0, 1.9), g.at(1.6, 0, 2.1), g.at(1.6, 0, 0.95)]
    p.polygon(hood, REED_MAT, shade(REED_MAT, 0.6))
    _wheel(p, lit, long / 2, 0.65, 0.65, 0.12, (110, 84, 58))
    _bar(p, g.at(-0.1, wide / 2, 0.85), g.at(-2.6, wide / 2, 0.05), 0.09 * M, (110, 84, 58))


def tea_estate() -> Sprite:
    """A tea estate round a yard open to its garden: along one edge the open leaf shed under
    thatch where the pickers' tall baskets of green leaf are weighed on a beam scale; in the
    corner the factory, red brick below and two withering lofts walled with timber louvres
    above, under red iron with a ventilator along its ridge and the tall chimney of its drier
    trailing smoke; in the yard a bullock cart of green leaf."""
    rng = random.Random(1880)
    p = Painter(64, 64, (32, 48))
    f = SITE
    trodden = ((-6, 9), (-1, 8.5), (4, 10.5), (3, 15.3), (-2, 15.3), (-6.5, 12.5))
    _worn(p, [yard(x, y) for x, y in trodden], 71)
    _tea_factory(p, f, *right_wing(7.0), rng, RIGHT_WING)
    _weighing_shed(p, f, *left_wing(8.0, clear_of(7.0) + 1.0), rng, LEFT_WING)
    _leaf_cart(p, standing(yard(-1.5, 11.5), RIGHT_WING), 0, 0, rng)
    return p.sprite()
