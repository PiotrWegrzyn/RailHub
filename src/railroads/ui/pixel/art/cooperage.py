"""The barrel maker: a cooperage of weatherboarded oak with its yard full of casks.

The workshop is the old one. Round it lies a yard of trodden earth strewn with shavings, where the
coopers raise casks in their hoops, bend the staves of one over a fire while a cooper drives its
hoops down, and roll the finished casks out to stand in pyramids and rows; fresh staves lean to
dry in long racks at the yard's end. The tell is the casks themselves, plenty of them, at their
true size."""

import math
import random
from collections.abc import Callable

from railroads.ui.pixel.art import grounds
from railroads.ui.pixel.art.homes import Frame
from railroads.ui.pixel.art.industry import (
    COOPER_ROOF,
    COOPER_WALL,
    IRON,
    OAK,
    SHAVINGS,
    STAVE,
    _cask,
    _cask_hoops,
    _cask_raised,
    _cask_stack,
    _cask_staves,
    _cooper_shavings,
    _on_roof,
    _roof_rows,
)
from railroads.ui.pixel.art.painter import RGB, STONE, TIMBER, Painter, Point, Sprite, shade
from railroads.ui.pixel.art.parts import METRE, _bar, _on_wall, _patch, _turned

M = METRE

COOP_SKIN: RGB = (226, 184, 152)
COOP_APRON: RGB = (122, 82, 52)
COOP_SHIRT: RGB = (226, 222, 208)
COOP_NEW_OAK: RGB = shade(OAK, 1.16)
COOP_OLD_OAK: RGB = shade(OAK, 0.82)


def _coop_ground(p: Painter, f: Frame) -> None:
    """The yard of trodden earth before the workshop and under its lean-to, reaching out to the
    stave racks at one end and the stacks of finished casks at the other, its edge frayed into the
    grass; and shavings strewn over it, thickest where the coopers work."""
    grounds.lay_ground(
        p,
        f,
        [
            (-8.8, 2.4),
            (-8.4, -3.6),
            (-4.0, -5.8),
            (6.0, -6.4),
            (13.0, -6.6),
            (18.6, -6.2),
            (20.6, -3.0),
            (20.4, 1.0),
            (17.4, 3.0),
            (17.0, 8.2),
            (12.0, 8.2),
            (12.0, 2.6),
        ],
        "earth",
        fray=0.8,
        seed=31,
    )
    rng = random.Random(1450)
    spots = []
    for cu, cv, spread, count in (
        (5.0, -2.2, 3.4, 26),
        (1.2, -2.6, 1.6, 8),
        (-4.8, -2.4, 2.6, 10),
        (10.4, -3.4, 2.0, 8),
    ):
        for _ in range(count):
            a = rng.uniform(0, 2 * math.pi)
            d = spread * math.sqrt(rng.random())
            spots.append(f.at(cu + d * math.cos(a), cv + d * math.sin(a) * 0.7))
    _cooper_shavings(p, spots)
    for k, (x, y) in enumerate(spots[::3]):
        q = 0.12 * M
        p.line([(x - q, y), (x + q, y - q / 2)], shade(SHAVINGS, 0.78 + 0.04 * (k % 3)))


def _coop_shavings_heap(p: Painter, f: Frame, u: float, v: float) -> None:
    """A heap of oak shavings swept up by the workshop door, curls catching the light on it."""
    x, y = f.at(u, v)
    p.soft([(x - 1.3 * M, y - 0.5 * M, x + 1.4 * M, y + 0.6 * M)], (60, 48, 34), 0.35, 0.15)
    p.ellipse(x - 1.1 * M, y - 0.9 * M, x + 1.1 * M, y + 0.45 * M, shade(SHAVINGS, 0.88))
    p.blob(x - 0.8 * M, y - 0.85 * M, x + 0.5 * M, y - 0.1 * M, SHAVINGS)
    rng = random.Random(7)
    for _ in range(9):
        cx = x + rng.uniform(-0.8, 0.8) * M
        cy = y + rng.uniform(-0.7, 0.2) * M
        p.blob(cx - 0.1 * M, cy - 0.05 * M, cx + 0.1 * M, cy + 0.05 * M, shade(SHAVINGS, 1.08))


def _coop_stave_rack(p: Painter, f: Frame, u0: float, u1: float, v: float) -> None:
    """A long rack of fresh staves drying in the air: a rail on posts 1.3 m up running along u at
    `v`, and staves leant against it from both sides in a steep tent, each a touch lighter or
    darker than the next, their feet in the earth."""
    high, foot = 1.3, 0.42
    rng = random.Random(int(u0 * 10 + v * 3))
    staves = [u0 + 0.15 + 0.17 * k for k in range(int((u1 - u0 - 0.3) / 0.17) + 1)]
    for u in staves:
        tone = shade(STAVE, 0.62 * rng.uniform(0.92, 1.06))
        _bar(p, f.at(u, v + foot, 0), f.at(u, v + 0.04, high), 0.1 * M, tone)
    for u in (u0, u1):
        _bar(p, f.at(u, v, 0), f.at(u, v, high + 0.12), 0.14 * M, shade(TIMBER, 0.62))
    _bar(p, f.at(u0, v, high), f.at(u1, v, high), 0.12 * M, shade(TIMBER, 0.75))
    for u in staves:
        tone = shade(STAVE, rng.uniform(0.9, 1.08))
        lean = rng.uniform(-0.03, 0.03)
        _bar(p, f.at(u + lean, v - foot, 0), f.at(u, v - 0.04, high + 0.05), 0.09 * M, tone)
        _bar(
            p,
            f.at(u + lean + 0.03, v - foot + 0.02, 0.05),
            f.at(u + 0.03, v - 0.02, high),
            0.03 * M,
            shade(tone, 1.12),
        )


def _coop_cooper(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    facing: int = -1,
    *,
    hammer: bool = True,
    shirt: RGB = COOP_SHIRT,
    cap: RGB = (70, 62, 54),
) -> None:
    """A cooper at work standing at (u, v), 1.75 m: dark trousers, shirt sleeves rolled up under a
    leather apron and a cap, facing left (`facing` -1) or right (1); with `hammer` an arm raised
    over his head swinging a hammer down on the hoop driver held in the other hand."""
    x, y = f.at(u, v)
    k = M
    d = facing
    legs = (58, 54, 56)
    _bar(p, (x - 0.1 * k, y), (x - 0.1 * k, y - 0.85 * k), 0.17 * k, shade(legs, 0.9))
    _bar(p, (x + 0.1 * k, y), (x + 0.1 * k, y - 0.85 * k), 0.17 * k, shade(legs, 0.72))
    body = [(-0.24, 0.82), (0.24, 0.82), (0.21, 1.48), (-0.21, 1.48)]
    p.polygon([(x + a * k, y - b * k) for a, b in body], shirt)
    shaded = [(0.06, 0.82), (0.24, 0.82), (0.21, 1.48), (0.06, 1.48)]
    p.polygon([(x + a * k, y - b * k) for a, b in shaded], shade(shirt, 0.8))
    apron = [(-0.22, 0.55), (0.22, 0.55), (0.18, 1.36), (-0.18, 1.36)]
    p.polygon([(x + a * k, y - b * k) for a, b in apron], COOP_APRON)
    p.blob(x - 0.13 * k, y - 1.76 * k, x + 0.13 * k, y - 1.46 * k, COOP_SKIN)
    p.blob(x - 0.16 * k, y - 1.84 * k, x + 0.16 * k, y - 1.66 * k, cap)
    if hammer:
        shoulder = (x + d * 0.16 * k, y - 1.42 * k)
        hand = (x + d * 0.2 * k, y - 2.05 * k)
        _bar(p, shoulder, hand, 0.1 * k, shade(shirt, 0.92))
        head = (x + d * 0.55 * k, y - 2.12 * k)
        _bar(p, hand, head, 0.05 * k, (120, 90, 60))
        _bar(p, (head[0], head[1] - 0.1 * k), (head[0], head[1] + 0.1 * k), 0.12 * k, IRON)
        low = (x + d * 0.42 * k, y - 1.12 * k)
        _bar(p, (x - d * 0.1 * k, y - 1.4 * k), low, 0.1 * k, shade(shirt, 0.85))
        _bar(p, low, (low[0] + d * 0.12 * k, low[1] + 0.12 * k), 0.08 * k, IRON)
    else:
        for side in (-1, 1):
            hand = (x + side * 0.3 * k + d * 0.25 * k, y - 0.95 * k)
            _bar(p, (x + side * 0.2 * k, y - 1.42 * k), hand, 0.1 * k, shade(shirt, 0.9))


def _coop_rolled_cask(p: Painter, f: Frame, u: float, v: float) -> None:
    """A finished cask being rolled out along the yard by a cooper stooped behind it."""
    _cask(p, *f.at(u, v), "u")
    _coop_cooper(p, f, u - 1.0, v + 0.1, 1, hammer=False)


def _coop_block(p: Painter, f: Frame, u: float, v: float) -> None:
    """The cooper's chopping block, a round of elm with an adze stuck in it."""
    sx, sy = f.at(u, v)
    _turned(p, sx, sy, [(0, 0.36 * M), (0.55 * M, 0.34 * M)], shade(OAK, 0.85), shade(STAVE, 1.05))
    _bar(
        p, (sx - 0.1 * M, sy - 0.55 * M), (sx + 0.4 * M, sy - 1.1 * M), 0.07 * M, shade(TIMBER, 0.7)
    )
    _bar(p, (sx + 0.3 * M, sy - 1.15 * M), (sx + 0.55 * M, sy - 0.95 * M), 0.14 * M, IRON)


def _coop_standing(p: Painter, f: Frame, spots: list[tuple[float, float]], wood: RGB) -> None:
    """Casks stood on end at `spots` (u, v), drawn from the back, each with a soft shadow."""
    for u, v in sorted(spots, key=lambda q: q[1] - q[0], reverse=True):
        x, y = f.at(u, v)
        p.soft([(x - 0.3 * M, y - 0.3 * M, x + 0.9 * M, y + 0.35 * M)], (34, 30, 24), 0.4, 0.12)
        _cask(p, x, y, "up", wood)


def _coop_workshop(p: Painter, at: Callable[[float, float], Point], up) -> None:
    """The workshop as it always stood: weatherboarded oak under an iron-grey roof, its big doors
    open on a cask in the dark inside, a smoking stove pipe, and an open lean-to of seasoning
    staves at its end."""
    m = METRE
    length, depth, high = 12 * m, 7 * m, 4.6 * m
    top = p.hall(*at(6, 5.5), length, depth, high, COOPER_WALL, None)
    left, front, right, _ = top
    for a, b, tone in ((left, front, 1.0), (front, right, 0.78)):
        for k in range(1, 10):
            _bar(
                p,
                _on_wall(a, b, 0, high * k / 10),
                _on_wall(a, b, 1, high * k / 10),
                0.05 * m,
                shade(COOPER_WALL, 0.78 * tone),
            )
        _patch(p, a, b, (0, 1), (high - 0.4 * m, high), shade(STONE, 0.8 * tone))
        for t in (0.0, 1.0):
            _bar(
                p,
                _on_wall(a, b, t, 0),
                _on_wall(a, b, t, high),
                0.2 * m,
                shade(COOPER_WALL, 0.6 * tone),
            )
    _patch(p, left, front, (0.4, 0.7), (1.0 * m, high - 0.05 * m), (36, 30, 28))
    for t0, t1 in ((0.33, 0.4), (0.7, 0.77)):
        _patch(p, left, front, (t0, t1), (1.0 * m, high - 0.05 * m), shade(COOPER_WALL, 1.12))
        _bar(
            p,
            _on_wall(left, front, t0, 1.0 * m),
            _on_wall(left, front, t1, high),
            0.08 * m,
            shade(COOPER_WALL, 0.7),
        )
    _bar(
        p,
        _on_wall(left, front, 0.38, 0.85 * m),
        _on_wall(left, front, 0.72, 0.85 * m),
        0.2 * m,
        shade(COOPER_WALL, 0.6),
    )
    _cask(p, *_on_wall(left, front, 0.6, high - 0.3 * m), "up")
    for t in (0.86,):
        _patch(p, left, front, (t - 0.05, t + 0.05), (1.4 * m, 2.6 * m), (54, 58, 70))
        _bar(
            p,
            _on_wall(left, front, t, 1.4 * m),
            _on_wall(left, front, t, 2.6 * m),
            0.06 * m,
            shade(COOPER_WALL, 1.2),
        )
        _bar(
            p,
            _on_wall(left, front, t - 0.05, 2.0 * m),
            _on_wall(left, front, t + 0.05, 2.0 * m),
            0.06 * m,
            shade(COOPER_WALL, 1.2),
        )
    _patch(p, front, right, (0.35, 0.65), (1.4 * m, 2.6 * m), shade((54, 58, 70), 0.85))
    p.gable(top, 2.6 * m, COOPER_ROOF, COOPER_WALL)
    _roof_rows(p, top, 2.6 * m, COOPER_ROOF, (0.5,))
    px, py = _on_roof(top, 2.6 * m, 0.25, 0.6)
    _bar(p, (px, py), (px, py - 2.2 * m), 0.3 * m, IRON)
    _bar(
        p, (px - 0.35 * m, py - 2.2 * m), (px + 0.35 * m, py - 2.2 * m), 0.15 * m, shade(IRON, 0.7)
    )
    p.soft(
        [
            (px - 0.3 * m, py - 3.8 * m, px + 0.9 * m, py - 2.6 * m),
            (px + 0.4 * m, py - 5.2 * m, px + 1.8 * m, py - 3.9 * m),
        ],
        (190, 188, 190),
        0.6,
        0.3,
    )
    roof_low, roof_high = 2.4, 3.6
    for u, v in ((16, 3.6), (16, 7.6)):
        _bar(p, at(u, v), up(u, v, roof_low), 0.16 * m, shade(TIMBER, 0.7))
    _cask_staves(p, *at(14.2, 5.6), 9)
    _cask_staves(p, *at(14.2, 4.0), 6)
    p.polygon(
        [
            up(12, 3.3, roof_high),
            up(16.4, 3.3, roof_low),
            up(16.4, 8, roof_low),
            up(12, 8, roof_high),
        ],
        shade(COOPER_ROOF, 1.1),
        shade(COOPER_ROOF, 0.7),
    )


def barrel_maker() -> Sprite:
    """A cooperage: a weatherboarded oak workshop 12 by 7 m under an iron-grey roof, its big
    doors open on a cask standing in the dark inside, a smoking stove pipe and an open lean-to of
    seasoning staves at its end; in its yard of trodden earth strewn with shavings, long racks of
    fresh staves leant up to dry and cribs of them stacked, iron hoops leant against the wall,
    casks being raised in their hoops and one over a fire to bend its staves while a cooper
    drives its hoops down, a chopping block with an adze, a heap of swept shavings, a cooper
    rolling a finished cask out, and the finished oak casks everywhere: stacked in pyramids, in
    rows stood on end before the lean-to and lying ready to go."""
    m = METRE
    p = Painter(40, 34, (19, 22))
    f = Frame(-7 * m, -2.5 * m)

    def at(u: float, v: float) -> Point:
        return f.at(u, v)

    def up(u: float, v: float, z: float) -> Point:
        return f.at(u, v, z)

    _coop_ground(p, f)
    _coop_workshop(p, at, up)
    steps: list[tuple[float, Callable[[], None]]] = [
        (6.6, lambda: _coop_stave_rack(p, f, -8.0, -3.4, -1.0)),
        (4.4, lambda: _coop_stave_rack(p, f, -7.6, -3.0, -3.4)),
        (3.2, lambda: _cask_staves(p, *at(-2.0, 1.0), 7)),
        (0.0, lambda: _cask_staves(p, *at(-1.2, -1.4), 5)),
        (1.4, lambda: _cask_hoops(p, *at(0.6, 2), (0.5, 0.45, 0.42, 0.5))),
        (-4.0, lambda: _coop_shavings_heap(p, f, 5.2, 0.9)),
        (-4.2, lambda: _cask_raised(p, *at(2.6, -1.6))),
        (-5.6, lambda: _coop_cooper(p, f, 3.5, -2.1, -1)),
        (-7.0, lambda: _cask_raised(p, *at(4.6, -2.8))),
        (-4.2, lambda: _coop_block(p, f, 0.6, -3.6)),
        (-10.2, lambda: _cask_raised(p, *at(7.4, -3.2), fire=True)),
        (-11.6, lambda: _coop_cooper(p, f, 8.4, -3.2, -1)),
        (
            -12.4,
            lambda: _coop_standing(
                p,
                f,
                [(12.8 + 0.92 * k, 2.2) for k in range(4)]
                + [(13.2 + 0.92 * k, 1.3) for k in range(4)],
                OAK,
            ),
        ),
        (-14.0, lambda: _cask_stack(p, *at(12.4, -1.0), (4, 3, 2, 1), wood=COOP_NEW_OAK)),
        (-14.6, lambda: _coop_rolled_cask(p, f, 11.0, -3.6)),
        (-17.4, lambda: _cask_stack(p, *at(18.4, 1.2), (3, 2, 1), "u")),
        (-19.4, lambda: _cask_stack(p, *at(13.2, -4.6), (5, 4, 3, 2, 1), wood=COOP_OLD_OAK)),
        (
            -20.6,
            lambda: _coop_standing(
                p, f, [(18.6, -1.4), (19.5, -1.8), (18.9, -2.5), (19.8, -2.8)], COOP_OLD_OAK
            ),
        ),
    ]
    for _, draw in sorted(steps, key=lambda step: step[0], reverse=True):
        draw()
    return p.sprite()
