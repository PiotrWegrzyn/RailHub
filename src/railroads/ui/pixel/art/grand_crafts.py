"""Parts of the works of the crafts grown into industry drawn in painter units, which the big
shoe factory, carpet weaver, saddler and tannery (craft_works) and the mega works are built from:
lines of carpets airing and their sashes, tannery drying lofts and their doors, a horse-gin bark
mill, the shoe works' front, vans and wagons."""

import math
from collections.abc import Callable
from itertools import pairwise

from railroads.ui.pixel.art import grounds
from railroads.ui.pixel.art.crafts import (
    GILT,
    SADDLER_BAY,
    WEAVE_CREAM,
    WEAVE_INDIGO,
    WEAVE_RUGS,
    _hip,
    _saddle_horse,
    _weave_hanging,
)
from railroads.ui.pixel.art.industry import (
    SHOE_BRICK,
    SHOE_LAMPLIT,
    SHOE_TRIM,
    TAN_OAK,
    TAN_OCHRE,
    TAN_ROOF,
    TAN_SLAT,
    _round_head,
    _shoe_window,
    _spoked_wheel,
    _stains,
    _tan_louvres,
)
from railroads.ui.pixel.art.painter import (
    RGB,
    WINDOW,
    Painter,
    Point,
    Top,
    shade,
)
from railroads.ui.pixel.art.parts import (
    BEAST,
    METRE,
    _bar,
    _iso,
    _on_wall,
    _patch,
    _plinth,
    _ridge,
    _tiles,
    _turned,
)


def _crafts_lay(
    p: Painter,
    at: Callable[[float, float], Point],
    corners: list[tuple[float, float]],
    surface: str,
    seed: int = 0,
    cut: float = 3.0,
    kerb: bool = False,
) -> None:
    """Lays `surface` over the ground inside `corners`, placed on the ground by `at`, every corner
    cut `cut` of their units back so the yard follows the work rather than a ruled outline."""
    outline = []
    for k, (u, v) in enumerate(corners):
        for nu, nv in (corners[k - 1], corners[(k + 1) % len(corners)]):
            t = min(cut / max(math.hypot(nu - u, nv - v), 1e-6), 0.4)
            outline.append(at(u + (nu - u) * t, v + (nv - v) * t))
    grounds.lay(p, outline, surface, kerb=kerb, seed=seed)


DYE_BRICK: RGB = (176, 96, 70)


def _weave_line(
    p: Painter,
    at: Callable[[float, float], Point],
    u: tuple[float, float],
    v: float,
    tall: float,
    rugs: tuple[tuple[float, float, int], ...],
) -> None:
    """A line strung along the lit walls from `u[0]` to `u[1]` at `v`, `tall` metres up on two
    posts, where `at` places a spot on the ground, with carpets thrown over it to air, each
    `(start, width, colourway)` along it, hanging a metre short of the ground."""
    m = METRE

    def up(uu: float, z: float) -> Point:
        x, y = at(uu, v)
        return x, y - z * m

    post = (108, 80, 54)
    for uu in u:
        _bar(p, at(uu, v), up(uu, tall + 0.2), 0.14 * m, post)
    _bar(p, up(u[0] - 0.1, tall), up(u[1] + 0.1, tall), 0.06 * m, (90, 86, 80))
    for start, wide, k in rugs:
        _weave_hanging(
            p, *up(start, tall), wide * m, (tall - 0.6) * m, WEAVE_RUGS[k % len(WEAVE_RUGS)]
        )


def _weave_sash(
    p: Painter,
    a: Point,
    b: Point,
    length: float,
    t: float,
    span: tuple[float, float],
    tone: float = 1.0,
) -> None:
    """A window 1.4 m wide in an indigo frame about `t` along the wall under the edge from `a`
    to `b`, which is `length` units long, from `span[0]` to `span[1]` down it, with a cream
    glazing cross."""
    m = METRE
    half = 0.7 * m / length
    _patch(
        p,
        a,
        b,
        (t - half - 0.15 * m / length, t + half + 0.15 * m / length),
        (span[0] - 0.15 * m, span[1] + 0.1 * m),
        shade(WEAVE_INDIGO, tone),
    )
    _patch(p, a, b, (t - half, t + half), span, shade(WINDOW, 1.05 * tone))
    _bar(
        p,
        _on_wall(a, b, t, span[0]),
        _on_wall(a, b, t, span[1]),
        0.08 * m,
        shade(WEAVE_CREAM, tone),
    )
    d = span[0] + (span[1] - span[0]) * 0.35
    _bar(
        p,
        _on_wall(a, b, t - half, d),
        _on_wall(a, b, t + half, d),
        0.08 * m,
        shade(WEAVE_CREAM, tone),
    )


def _leather_loft_block(
    p: Painter,
    x: float,
    y: float,
    length: float,
    depth: float,
    low: float,
    lofts: int,
    rise: float,
    vents: int,
    hipped: bool = False,
) -> Top:
    """A tannery block standing on (x, y), `length` by `depth` units: a beamhouse `low` high of
    ochre-washed walls, jettied over it `lofts` storeys of louvred drying loft with hides
    glimpsed through the slats, under a steep chestnut-tiled roof `rise` high, hipped if
    `hipped`, with `vents` louvred vents on its ridge. Returns the corners of the beamhouse's
    top."""
    m = METRE
    beam = p.hall(x, y, length, depth, low, TAN_OCHRE, None)
    left, front, _, _ = beam
    _plinth(p, beam, low, TAN_OCHRE, 0.6 * m)
    _stains(p, left, front, low, (0.04, 0.2, 0.5, 0.7, 0.95), shade(TAN_OCHRE, 0.72), 1.4 * m)
    storey = 2.7 * m
    loft = p.hall(x, y - low, length + 0.8 * m, depth + 0.8 * m, storey * lofts, TAN_OAK, None)
    l_left, l_front, l_right, _ = loft
    for a, b, size, tone in ((l_left, l_front, length, 1.0), (l_front, l_right, depth, 0.78)):
        bays = max(2, round(size / (2.6 * m)))
        for k in range(lofts):
            _tan_louvres(p, a, b, bays, (0.2 * m + storey * k, storey * (k + 1) - 0.1 * m), tone)
    if hipped:
        _hip(p, loft, rise, 0.36, TAN_ROOF, (0.25, 0.5, 0.75))
    else:
        p.gable(loft, rise, TAN_ROOF, TAN_OAK)
        _tiles(p, loft, rise, TAN_ROOF, (0.2, 0.4, 0.6, 0.8))
    back, front_ridge = _ridge(loft, rise)
    for k in range(vents):
        vx, vy = _on_wall(back, front_ridge, (k + 0.5) / vents, 0)
        vent = p.hall(
            vx, vy + 0.5 * m, min(4.5 * m, length / vents * 0.6), 2 * m, 1.9 * m, (40, 32, 28), None
        )
        v_left, v_front, v_right, _ = vent
        for a, b, tone in ((v_left, v_front, 1.0), (v_front, v_right, 0.78)):
            for r in range(4):
                d = (0.25 + 0.3 * r) * m
                _patch(p, a, b, (0, 1), (d, d + 0.17 * m), shade(TAN_SLAT, tone * 1.1))
        p.gable(vent, 1.0 * m, shade(TAN_ROOF, 0.9), (40, 32, 28))
    return beam


def _leather_doors(
    p: Painter,
    a: Point,
    b: Point,
    length: float,
    spots: tuple[float, ...],
    low: float,
    windows: tuple[float, ...],
) -> None:
    """Arched beamhouse doors at `spots` and barred windows at `windows` along the wall under the
    edge from `a` to `b`, which is `length` units long, its foot `low` down it."""
    m = METRE
    for t in spots:
        p.polygon(_round_head(a, b, length, t, 3 * m, low - 3.5 * m, low), shade(TAN_OCHRE, 0.78))
        p.polygon(_round_head(a, b, length, t, 2.6 * m, low - 3.3 * m, low), (52, 40, 34))
        _patch(
            p,
            a,
            b,
            (t - 1.3 * m / length, t - 0.02 * m / length),
            (low - 2.3 * m, low),
            (110, 74, 48),
        )
    for t in windows:
        _patch(
            p,
            a,
            b,
            (t - 0.6 * m / length, t + 0.6 * m / length),
            (low - 3.2 * m, low - 1.6 * m),
            (52, 44, 40),
        )
        for s in (t - 0.25 * m / length, t + 0.25 * m / length):
            _bar(
                p,
                _on_wall(a, b, s, low - 3.2 * m),
                _on_wall(a, b, s, low - 1.6 * m),
                0.07 * m,
                (40, 34, 32),
            )


def _leather_gin(p: Painter, x: float, y: float) -> None:
    """A horse-gin bark mill standing on (x, y): a round house 6 m across of ochre-washed walls
    under a conical tiled roof with a little louvred cap, a dark door, and outside it a sweep
    turning its shaft with a horse walking round at its end, bark heaped by its door."""
    m = METRE
    r = 3.0 * m
    _turned(p, x, y, [(0, r), (3.0 * m, r)], TAN_OCHRE)
    _turned(
        p,
        x,
        y - 3.0 * m,
        [(0, r * 1.18), (0.2 * m, r * 1.18), (3.6 * m, 0.45 * m), (3.6 * m, 0)],
        TAN_ROOF,
    )
    _turned(
        p, x, y - 6.4 * m, [(0, 0.5 * m), (0.8 * m, 0.5 * m)], (40, 32, 28), shade(TAN_ROOF, 0.9)
    )
    p.polygon([(x - 0.7 * m, y - 7.2 * m), (x + 0.7 * m, y - 7.2 * m), (x, y - 8.0 * m)], TAN_ROOF)
    p.polygon(
        [
            (x - 2.2 * m, y + 0.6 * m),
            (x - 1.0 * m, y + 1.2 * m),
            (x - 1.0 * m, y - 1.3 * m),
            (x - 2.2 * m, y - 1.9 * m),
        ],
        (52, 40, 34),
    )
    hx, hy = _iso(x, y, 1.0 * m, -4.6 * m)
    _bar(p, (x + 0.6 * r, y - 1.2 * m), (hx, hy - 1.4 * m), 0.18 * m, shade(TAN_OAK, 1.2))
    _saddle_horse(p, hx - 0.4 * m, hy, (96, 70, 52), -1, None)


def _leather_wheel(p: Painter, x: float, y: float, r: float) -> None:
    """An undershot waterwheel `r` units across its middle turning on an axle at (x, y), seen
    edge on along the shaded walls: an oak rim and spokes, paddles round it and white water
    breaking under it."""
    m = METRE

    def rim(a: float, k: float = 1.0) -> Point:
        return x + math.cos(a) * r * k, y - math.cos(a) * r * k / 2 - math.sin(a) * r * k

    oak = shade(TAN_OAK, 1.15)
    turns = [2 * math.pi * k / 16 for k in range(17)]
    for a0, a1 in pairwise(turns):
        _bar(p, rim(a0), rim(a1), 0.28 * m, oak)
    for k in range(8):
        a = 2 * math.pi * k / 8
        _bar(p, (x, y), rim(a, 0.95), 0.14 * m, shade(oak, 0.85))
    for k in range(16):
        a = 2 * math.pi * k / 16 + 0.1
        _bar(p, rim(a, 0.92), rim(a, 1.12), 0.3 * m, shade(oak, 0.7))
    p.blob(x - 0.3 * m, y - 0.3 * m, x + 0.3 * m, y + 0.3 * m, (50, 46, 44))
    wx, wy = rim(-math.pi / 2)
    p.soft([(wx - 1.6 * m, wy - 0.6 * m, wx + 1.6 * m, wy + 0.6 * m)], (236, 244, 248), 0.8, 0.3)


def _leather_front(
    p: Painter,
    top: Top,
    length: float,
    depth: float,
    high: float,
    floors: int,
    bays: int,
    sides: int,
) -> None:
    """The walls of a brick shoe works `high` units up with `floors` floors: a plinth, cream
    bands at every floor, pilasters between `bays` bays along its lit wall and `sides` along its
    shaded one, and in each bay a tall window of small panes with stitching benches lit behind
    it."""
    m = METRE
    left, front, right, _ = top
    wall = SHOE_BRICK
    _plinth(p, top, high, wall, 0.6 * m)
    storey = (high - 0.6 * m) / floors
    for a, b, count, tone in ((left, front, bays, 0.88), (front, right, sides, 0.7)):
        for k in range(count + 1):
            t = k / count
            _bar(p, _on_wall(a, b, t, 0.6 * m), _on_wall(a, b, t, high), 0.5 * m, shade(wall, tone))
    for a, b, tone in ((left, front, 1.0), (front, right, 0.78)):
        _patch(p, a, b, (0, 1), (0, 0.6 * m), shade(SHOE_TRIM, tone))
        for f in range(1, floors):
            d = 0.6 * m + storey * f
            _patch(p, a, b, (0, 1), (d - 0.12 * m, d + 0.12 * m), shade(SHOE_TRIM, tone))
    for a, b, size, count, tone in (
        (left, front, length, bays, 1.0),
        (front, right, depth, sides, 0.78),
    ):
        for k in range(count):
            t = (k + 0.5) / count
            for f in range(floors):
                head = 0.6 * m + storey * f + 0.9 * m
                _shoe_window(
                    p,
                    a,
                    b,
                    size,
                    t,
                    min(1.8 * m, size / count * 0.55),
                    (head, head + storey - 1.7 * m),
                    tone,
                )


def _leather_van(p: Painter, x: float, y: float, body: RGB) -> None:
    """A closed delivery van of the shoe works standing at (x, y), side on and heading left, a
    horse in harness before it, its box body painted `body` with a gilt band along it, on big
    spoked wheels; drawn twice its size like its horse (BEAST)."""
    m = BEAST

    def at(s: float, h: float) -> Point:
        return x + s * m, y - h * m

    p.blob(x - 2.6 * m, y - 0.25 * m, x + 1.6 * m, y + 0.35 * m, (50, 48, 44), 120)
    p.polygon([at(-1.0, 0.75), at(-1.0, 2.2), at(1.2, 2.2), at(1.2, 0.75)], body, shade(body, 0.6))
    p.polygon([at(-1.05, 2.2), at(1.25, 2.2), at(1.2, 2.32), at(-1.0, 2.32)], shade(body, 0.7))
    p.polygon([at(-0.9, 1.75), at(1.1, 1.75), at(1.1, 1.62), at(-0.9, 1.62)], GILT)
    for s in (-0.3, 0.4):
        _bar(p, at(s, 0.8), at(s, 1.55), 0.03 * m, shade(body, 0.7))
    p.polygon([at(-1.0, 1.4), at(-1.4, 1.35), at(-1.45, 1.9), at(-1.0, 1.95)], shade(body, 0.8))
    _spoked_wheel(p, *at(-0.6, 0.45), 0.45 * m)
    _spoked_wheel(p, *at(0.75, 0.55), 0.55 * m)
    _bar(p, at(-1.0, 0.8), at(-1.7, 1.05), 0.06 * m, (40, 36, 34))
    _saddle_horse(p, *at(-2.8, 0), SADDLER_BAY, -1, None, m)


SHOE_CONCRETE: RGB = (214, 208, 196)
SHOE_STEEL: RGB = (66, 74, 86)


def _leather_grid(
    p: Painter, x: float, y: float, length: float, depth: float, floors: int, storey: float
) -> Top:
    """A modern shoe works standing on (x, y), `length` by `depth` units and `floors` storeys
    `storey` units high: a frame of pale concrete on a grid of 6 m bays, red brick under the
    sills and wide steel windows of many panes filling the rest, the benches lit behind them,
    and a flat roof behind a concrete parapet with roof lights. Returns the corners of its
    top."""
    m = METRE
    high = floors * storey + 0.8 * m
    top = p.hall(x, y, length, depth, high, SHOE_BRICK, (92, 88, 90))
    left, front, right, back = top
    for a, b, size, tone in ((left, front, length, 1.0), (front, right, depth, 0.78)):
        bays = max(1, round(size / (6.15 * m)))
        for f in range(floors):
            d0 = 0.8 * m + storey * f
            _patch(p, a, b, (0, 1), (d0 - 0.45 * m, d0), shade(SHOE_CONCRETE, tone))
            glass = (d0 + 0.2 * m, d0 + storey - 1.0 * m)
            _patch(p, a, b, (0, 1), glass, shade((150, 170, 184), tone))
            _patch(
                p,
                a,
                b,
                (0, 1),
                (glass[0] + (glass[1] - glass[0]) * 0.45, glass[1]),
                shade(SHOE_LAMPLIT, tone * 0.95),
            )
            _patch(p, a, b, (0, 1), (glass[1] - 0.35 * m, glass[1]), shade((92, 60, 42), tone))
            panes = bays * 6
            for k in range(1, panes):
                _bar(
                    p,
                    _on_wall(a, b, k / panes, glass[0]),
                    _on_wall(a, b, k / panes, glass[1]),
                    0.06 * m,
                    shade(SHOE_STEEL, tone),
                )
            for d in (glass[0] + (glass[1] - glass[0]) * 0.4,):
                _bar(
                    p, _on_wall(a, b, 0, d), _on_wall(a, b, 1, d), 0.06 * m, shade(SHOE_STEEL, tone)
                )
        _patch(p, a, b, (0, 1), (high - 0.8 * m, high), shade(SHOE_CONCRETE, tone * 0.92))
        for k in range(bays + 1):
            t = k / bays
            _bar(
                p,
                _on_wall(a, b, t, 0),
                _on_wall(a, b, t, high),
                0.5 * m,
                shade(SHOE_CONCRETE, tone),
            )
    rim = [(px, py) for px, py in (left, front, right, back)]
    p.polygon(rim, (92, 88, 90), shade(SHOE_CONCRETE, 0.8))
    _bar(p, left, front, 0.25 * m, SHOE_CONCRETE)
    _bar(p, front, right, 0.25 * m, shade(SHOE_CONCRETE, 0.9))
    for k in range(3):
        cx, cy = _on_wall(
            _on_wall(left, back, 0.5, 0), _on_wall(front, right, 0.5, 0), (k + 0.5) / 3, 0
        )
        p.hall(cx, cy, length / 5, 2.0 * m, 0.8 * m, shade(SHOE_CONCRETE, 0.9), (150, 186, 206))
    return top


def _leather_wagon(p: Painter, x: float, y: float, colour: RGB) -> None:
    """A covered goods wagon 9 m long standing on rails at (x, y) along the lit walls, its
    planked body painted `colour` with a sliding door, a curved grey roof and dark buffers and
    wheels."""
    m = METRE
    left, front, right, back = p.hall(x, y - 1.0 * m, 9 * m, 2.8 * m, 2.8 * m, colour, None)
    for a, b, tone in ((left, front, 1.0), (front, right, 0.78)):
        for k in range(1, 12):
            _bar(
                p,
                _on_wall(a, b, k / 12, 0.1 * m),
                _on_wall(a, b, k / 12, 2.7 * m),
                0.04 * m,
                shade(colour, 0.8 * tone),
            )
    _patch(p, left, front, (0.38, 0.62), (0.2 * m, 2.6 * m), shade(colour, 0.85))
    _bar(
        p,
        _on_wall(left, front, 0.5, 0.2 * m),
        _on_wall(left, front, 0.5, 2.6 * m),
        0.06 * m,
        shade(colour, 0.6),
    )
    _patch(p, left, front, (0.42, 0.58), (1.0 * m, 1.5 * m), GILT)
    roof = shade((150, 150, 150), 0.9)
    p.polygon([left, front, right, back], roof, shade(roof, 0.7))
    _bar(
        p,
        _on_wall(left, back, 0.5, -0.25 * m),
        _on_wall(front, right, 0.5, -0.25 * m),
        0.6 * m,
        shade(roof, 1.1),
    )
    for t in (0.18, 0.82):
        wx, wy = _on_wall(left, front, t, 3.25 * m)
        p.ellipse(wx - 0.5 * m, wy - 0.5 * m, wx + 0.5 * m, wy + 0.5 * m, (40, 38, 38))
    for t, dy in ((0, 1.9), (1, 1.9)):
        bx, by = _on_wall(left, front, t, dy * m)
        p.blob(bx - 0.25 * m, by - 0.25 * m, bx + 0.25 * m, by + 0.25 * m, (40, 38, 38))


def _leather_rails(
    p: Painter, at: Callable[[float, float], Point], u: tuple[float, float], v: float
) -> None:
    """A siding of standard gauge along the lit walls from `u[0]` to `u[1]` at `v`, where `at`
    places a spot on the ground: timber sleepers on ballast under two steel rails."""
    m = METRE
    grounds.lay(
        p,
        [at(u[0], v - 1.6), at(u[1], v - 1.6), at(u[1], v + 1.6), at(u[0], v + 1.6)],
        "gravel",
        fray=0.3,
        seed=61,
    )
    for k in range(int((u[1] - u[0]) / 0.7)):
        uu = u[0] + 0.35 + 0.7 * k
        _bar(p, at(uu, v - 1.25), at(uu, v + 1.25), 0.22 * m, (104, 82, 62))
    for side in (-0.72, 0.72):
        _bar(p, at(u[0], v + side), at(u[1], v + side), 0.1 * m, (70, 70, 76))
