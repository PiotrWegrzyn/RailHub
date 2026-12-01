"""The town theatre, taking half its cell and laid out in metres round its anchor so it can lie
on either half or stand turned (railroads.ui.pixel.art.half_works): cream stucco under green
copper, a portico of six white columns under a pediment with a gilt lyre, a ribbed dome with a
lantern over the auditorium and the tall stage house behind."""

import numpy as np

from railroads.ui.pixel.art.churches import _ribs
from railroads.ui.pixel.art.commerce import _lamp_post
from railroads.ui.pixel.art.crafts import (
    COLUMN,
    CURTAIN,
    GILT,
    THEATRE_WALL,
    _column,
    _hip,
    _playbills,
    _poster_pillar,
)
from railroads.ui.pixel.art.half_works import in_depth, lay_yard, site
from railroads.ui.pixel.art.homes import Frame
from railroads.ui.pixel.art.industry import _round_head
from railroads.ui.pixel.art.painter import VERDIGRIS, WINDOW, Painter, Point, Sprite, shade
from railroads.ui.pixel.art.parts import (
    METRE,
    _bands,
    _bar,
    _gable_across,
    _on_wall,
    _patch,
    _plinth,
    _tiles,
    _turned,
    _windows,
)

M = METRE

# The auditorium (u0, u1, v0, v1) and how high its walls stand, and the stage house behind it.
THEATRE_HOUSE = (-9.0, 9.0, -1.4, 7.6)
THEATRE_HIGH = 13.0
THEATRE_STAGE = (-5.0, 5.0, 7.6, 10.8)


def _stage_house(p: Painter, f: Frame) -> None:
    """The tall stage house behind the auditorium, banded, with a pair of windows in its end and
    a green copper gable roof."""
    u0, u1, v0, v1 = THEATRE_STAGE
    wall, high = THEATRE_WALL, 18 * M
    fly = p.hall(
        *f.at((u0 + u1) / 2, (v0 + v1) / 2), (u1 - u0) * M, (v1 - v0) * M, high, wall, None
    )
    _plinth(p, fly, high, wall, 0.8 * M)
    for drop in (0.5 * M, 6 * M):
        _bands(p, fly[0], fly[1], fly[2], drop, shade(wall, 0.9), shade(wall, 0.7))
    _windows(p, fly[1], fly[2], (0.3, 0.7), (2 * M,), 2.4 * M, shade(WINDOW, 0.8))
    p.gable(fly, 2.5 * M, VERDIGRIS, wall)
    _tiles(p, fly, 2.5 * M, VERDIGRIS)


def _auditorium(p: Painter, f: Frame) -> None:
    """The auditorium of cream stucco: a rusticated ground floor, tall arched windows over it and
    small ones in the attic, playbills in gilt frames, a hipped green copper roof, and over it a
    ribbed copper dome on a drum with round windows, crowned by a lantern and a gilt ball."""
    u0, u1, v0, v1 = THEATRE_HOUSE
    wall, high = THEATRE_WALL, THEATRE_HIGH * M
    length, depth = (u1 - u0) * M, (v1 - v0) * M
    cu, cv = (u0 + u1) / 2, (v0 + v1) / 2
    top = p.hall(*f.at(cu, cv), length, depth, high, wall, None)
    left, front, right, _ = top
    _plinth(p, top, high, wall, 0.8 * M)
    for drop in np.arange(8.6 * M, high - 0.8 * M, 0.9 * M):
        _bands(p, left, front, right, drop, shade(wall, 0.86), shade(wall, 0.66))
    for a, b, tone, span in ((left, front, 1.0, length), (front, right, 0.78, depth)):
        _patch(p, a, b, (0, 1), (0, 0.6 * M), shade(wall, 0.84 * tone))
        _patch(p, a, b, (0, 1), (0.6 * M, 1.6 * M), shade(COLUMN, tone))
        for k in range(1, round(span / M * 2)):
            t = k / round(span / M * 2)
            _bar(
                p,
                _on_wall(a, b, t, 0.75 * M),
                _on_wall(a, b, t, 1.5 * M),
                0.1 * M,
                shade(wall, 0.7 * tone),
            )
        _patch(p, a, b, (0, 1), (2.4 * M, 2.8 * M), shade(wall, 0.84 * tone))
        _patch(p, a, b, (0, 1), (7.8 * M, 8.2 * M), shade(wall, 0.88 * tone))
    for t in (0.12, 0.88):
        p.polygon(_round_head(left, front, length, t, 2.0 * M, 3.6 * M, 7.4 * M), shade(wall, 0.8))
        p.polygon(_round_head(left, front, length, t, 1.6 * M, 3.8 * M, 7.3 * M), WINDOW)
        _playbills(p, left, front, (t - 0.07, t + 0.07), 9.4 * M)
    for k in range(4):
        t = (k + 0.5) / 4
        p.polygon(_round_head(front, right, depth, t, 2.0 * M, 3.6 * M, 7.4 * M), shade(wall, 0.62))
        p.polygon(
            _round_head(front, right, depth, t, 1.6 * M, 3.8 * M, 7.3 * M), shade(WINDOW, 0.8)
        )
        p.polygon(
            _round_head(front, right, depth, t, 1.4 * M, 9.2 * M, 11.6 * M), shade(WINDOW, 0.8)
        )
    recess = shade(wall, 0.62)
    _patch(p, left, front, (0.25, 0.75), (1.6 * M, high), recess)
    for t in (0.36, 0.5, 0.64):
        p.polygon(_round_head(left, front, length, t, 2.0 * M, 8 * M, high - 1.2 * M), GILT)
        p.polygon(_round_head(left, front, length, t, 1.7 * M, 8.3 * M, high - 1.2 * M), CURTAIN)
        _bar(
            p,
            _on_wall(left, front, t, 9.4 * M),
            _on_wall(left, front, t, high - 1.2 * M),
            0.08 * M,
            shade(CURTAIN, 0.6),
        )
    _hip(p, top, 3.5 * M, 0.38, VERDIGRIS, (0.3, 0.6))
    dx, dy = f.at(cu, cv)
    base = dy - 15.5 * M
    _turned(p, dx, base, [(0, 3.4 * M), (2.4 * M, 3.4 * M)], wall)
    for t in (-0.75, -0.25, 0.3):
        ox = dx + 3.4 * M * t
        oy = base - 1.2 * M + 1.7 * M * (1 - t * t) ** 0.5
        p.ellipse(ox - 0.35 * M, oy - 0.5 * M, ox + 0.35 * M, oy + 0.5 * M, shade(WINDOW, 1.1))
    dome = [
        (0, 3.8 * M),
        (0.4 * M, 3.8 * M),
        (1.5 * M, 3.5 * M),
        (2.8 * M, 2.8 * M),
        (3.7 * M, 1.6 * M),
        (4.3 * M, 0.6 * M),
    ]
    crown = base - 2.4 * M
    _turned(p, dx, crown, dome, VERDIGRIS)
    _ribs(p, dx, crown, dome, (1.1, 1.75, 2.4), shade(VERDIGRIS, 1.3))
    _turned(p, dx, crown - 4.2 * M, [(0, 0.7 * M), (1.2 * M, 0.7 * M), (1.7 * M, 0)], wall)
    p.blob(dx - 0.3 * M, crown - 6.3 * M, dx + 0.3 * M, crown - 5.7 * M, GILT)
    for x, y in (left, front):
        p.polygon([(x - 0.35 * M, y), (x + 0.35 * M, y), (x, y - 1.2 * M)], GILT)
        p.blob(x - 0.3 * M, y - 1.5 * M, x + 0.3 * M, y - 0.9 * M, GILT)


def _portico(p: Painter, f: Frame) -> None:
    """The portico before the doors: a stone platform up three steps carpeted in red, six white
    columns, and on them a frieze lettered in gold under a pediment of green copper with a gilt
    lyre and gilt acroteria."""
    wall = THEATRE_WALL
    v0 = THEATRE_HOUSE[2]

    def up(u: float, v: float, z: float) -> Point:
        x, y = f.at(u, v)
        return x, y - z * M

    stone = shade(COLUMN, 0.92)
    p.hall(*f.at(0, v0 - 2), 10 * M, 4 * M, 1.2 * M, stone, shade(COLUMN, 0.96))
    carpet = [(v0, v0 - 4.0, 1.2)]
    for k, v in enumerate((v0 - 4.7, v0 - 5.4)):
        p.hall(*f.at(0, v + 0.35), (10.6 + 1.2 * k) * M, 0.7 * M, (0.8 - 0.4 * k) * M, stone, None)
        carpet.append((v + 0.7, v, 0.8 - 0.4 * k))
    for near, far, z in carpet:
        p.polygon([up(-0.8, near, z), up(0.8, near, z), up(0.8, far, z), up(-0.8, far, z)], CURTAIN)
        p.polygon(
            [up(-0.8, far, z), up(0.8, far, z), up(0.8, far, z - 0.4), up(-0.8, far, z - 0.4)],
            shade(CURTAIN, 0.8),
        )
    p.polygon(
        [up(-0.8, v0 - 5.4, 0), up(0.8, v0 - 5.4, 0), up(1.0, v0 - 7.2, 0), up(-1.0, v0 - 7.2, 0)],
        CURTAIN,
    )
    for v in (v0 - 1.2, v0 - 3.4):
        for u in (-4.0, 4.0) if v > v0 - 2 else (-4.0, -2.4, -0.8, 0.8, 2.4, 4.0):
            _column(p, *up(u, v, 1.2), 8.4 * M)
    ent = p.hall(*up(0, v0 - 2, 9.6), 10 * M, 4 * M, 1.6 * M, wall, None)
    e_left, e_front, e_right, _ = ent
    _bands(p, e_left, e_front, e_right, 0.25 * M, COLUMN, shade(COLUMN, 0.8))
    _patch(p, e_left, e_front, (0.2, 0.8), (0.65 * M, 1.15 * M), GILT)
    _gable_across(p, ent, 2.8 * M, VERDIGRIS, wall)
    lx, ly = _on_wall(e_left, e_front, 0.5, -0.9 * M)
    p.ellipse(lx - 0.8 * M, ly - 0.9 * M, lx + 0.8 * M, ly + 0.5 * M, GILT)
    p.ellipse(lx - 0.45 * M, ly - 0.55 * M, lx + 0.45 * M, ly + 0.2 * M, wall)
    for x, y in (_on_wall(e_left, e_front, 0.5, -2.8 * M), e_left, e_front):
        p.polygon([(x - 0.35 * M, y), (x + 0.35 * M, y), (x, y - 1.2 * M)], GILT)
        p.blob(x - 0.3 * M, y - 1.5 * M, x + 0.3 * M, y - 0.9 * M, GILT)


def theatre() -> Sprite:
    """A grand town theatre of cream stucco 18 by 11 m and 13 m high: a portico of six white
    columns under a pediment with a gilt lyre, its frieze lettered in gold, steps up to three red
    doors, tall arched windows over a rusticated ground floor, a balustrade and cornice, a
    hipped green copper roof crowned by a ribbed dome with a lantern, the tall stage house behind,
    lanterns either side of the steps, playbills in gilt frames and a poster pillar on the
    paved forecourt."""
    p, f = site(60, 22)
    v0 = THEATRE_HOUSE[2]
    lay_yard(p, f, [(-14, v0 - 10), (12, v0 - 10), (12, v0), (-14, v0)], "flagstones", 3, 0.3)
    in_depth(
        [
            (0.0, 11.25, lambda: _stage_house(p, f)),
            (0.0, 3.5, lambda: _auditorium(p, f)),
            (0.0, v0 - 3.0, lambda: _portico(p, f)),
            (-5.8, v0 - 6.2, lambda: _lamp_post(p, *f.at(-5.8, v0 - 6.2), 4, 2)),
            (5.8, v0 - 6.2, lambda: _lamp_post(p, *f.at(5.8, v0 - 6.2), 4, 2)),
            (-11.0, v0 - 5.0, lambda: _poster_pillar(p, *f.at(-11.0, v0 - 5.0))),
        ]
    )
    return p.sprite()
