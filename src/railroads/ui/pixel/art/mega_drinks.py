"""The mega distillery and sake brewery, each a works filling its whole cell: a Highland distillery
whitewashed round its gravel yard under two pagoda kilns, and a sake brewery of white kura round its
courtyard, a great green sugidama under the eaves of its shop."""

import math
import random
from collections.abc import Callable
from itertools import pairwise

from railroads.ui.pixel.art import grounds
from railroads.ui.pixel.art.bakeries import _figure
from railroads.ui.pixel.art.grand_food import (
    BAMBOO,
    CEDAR,
    RICE_STRAW,
    _drink_amber_door,
    _drink_bales,
    _drink_bond,
    _drink_drum,
    _drink_kiln,
    _drink_komodaru,
    _drink_kura,
    _drink_still_house,
    _drink_tarred,
)
from railroads.ui.pixel.art.homes import Frame
from railroads.ui.pixel.art.industry import (
    CHARRED,
    GILT,
    KAWARA,
    LATTICE,
    PLASTER,
    STILL_SLATE,
    SUGI,
    TAR,
    WHISKY,
    _cask,
    _cask_stack,
    _cask_straw_stack,
    _food_cart,
    _on_roof,
    _sake_noren,
    _sake_roof,
    _still_peat,
    _still_window,
    _still_worm,
)
from railroads.ui.pixel.art.painter import (
    BRICK,
    RGB,
    SHADOW,
    STONE,
    WHITEWASH,
    Painter,
    Point,
    Sprite,
    Top,
    along_hex,
    shade,
)
from railroads.ui.pixel.art.parts import (
    METRE,
    SCALE,
    _bands,
    _bar,
    _gable_across,
    _on_wall,
    _patch,
)
from railroads.ui.pixel.art.soy_and_miso import (
    PINE,
    _sm_handcart,
    _sm_person,
    _sm_steam,
    _sm_sugidama,
    _sm_well,
)
from railroads.ui.pixel.art.tank_works import _tank_clip

M = METRE
DRINKS_SITE = Frame(0.0, 0.0)

# The cell in painter units from its middle at house scale: half its width and the height of its
# upper corner over the middle; and the share of the way to each edge a building's foot may reach,
# inside the railing the game draws along the road (scenery.FOOT_REACH).
DRINKS_HALF = 16 / SCALE
DRINKS_TOP = DRINKS_HALF / math.sqrt(3)
DRINKS_REACH = 0.8
GRAVEL_TONE: RGB = (170, 160, 140)


def _drinks_at(u: float, v: float, z: float = 0.0) -> Point:
    return DRINKS_SITE.at(u, v, z)


def _drinks_hex(inset: float = 0.0) -> list[tuple[float, float]]:
    """The corners of the ground a building's foot may reach in its cell, `inset` metres in from
    its edges, in metres (u, v) from the middle: back, right top, right bottom, front, left bottom
    and left top."""
    half = DRINKS_HALF * DRINKS_REACH - inset * M * 1.15
    top = DRINKS_TOP * DRINKS_REACH - inset * M * 0.66
    corners = [(0, -top), (half, -top / 2), (half, top / 2), (0, top), (-half, top / 2)]
    corners.append((-half, -top / 2))
    return along_hex(((x / M + 2 * y / M) / 2, (x / M - 2 * y / M) / 2) for x, y in corners)


def _drinks_yard(
    p: Painter,
    corners: list[tuple[float, float]],
    surface: str,
    seed: int,
    inset: float = 1.4,
    fray: float = 0.9,
) -> None:
    """Lays `surface` over the ground inside `corners` (u, v), cut back to the cell `inset` metres
    in from where a foot may reach, so its frayed edge stays inside."""
    kept = _tank_clip(corners, _drinks_hex(inset))
    if kept:
        grounds.lay_ground(p, DRINKS_SITE, kept, surface, seed=seed, fray=fray)


def _drinks_cast(
    p: Painter, u: tuple[float, float], v: tuple[float, float], reach: float, alpha: float = 0.28
) -> None:
    """The shadow a block standing over `u` and `v` (from, to in metres) casts on the ground,
    falling `reach` metres away from the light, cut to the cell."""
    (u0, u1), (v0, v1) = u, v
    outline = [(u0, v0), (u1, v0), (u1 + reach, v0 + reach), (u1 + reach, v1 + reach)]
    outline += [(u0 + reach, v1 + reach), (u0, v1)]
    kept = _tank_clip(outline, _drinks_hex(0.3))
    if kept:
        p.glaze([_drinks_at(a, b) for a, b in kept], SHADOW[:3], alpha)


def _drinks_hall(
    p: Painter, u: float, v: float, length: float, depth: float, high: float, wall: RGB
) -> Top:
    """A block `length` metres along the lit walls and `depth` along the shaded ones, `high` to its
    eaves, standing with its middle on (u, v)."""
    return p.hall(*_drinks_at(u, v), length * M, depth * M, high * M, wall, None)


HESSIAN: RGB = (196, 172, 128)


def _still_malt_range(p: Painter, u: float, v: float, wide: float, long: float, high: float) -> Top:
    """A whitewashed malting range `wide` metres across its gabled end and `long` back along its
    shaded wall, `high` to its eaves, over a tarred plinth under slate: two rows of small black
    framed windows down its length, whisky-amber doors under a black board lettered in gold, and
    a taking-in door high in its gable."""
    top = _drinks_hall(p, u, v, wide, long, high, WHITEWASH)
    left, front, right, _ = top
    high_u, wide_u, long_u = high * M, wide * M, long * M
    _drink_tarred(p, top, high_u)
    count = max(3, round(long / 2.6))
    door = count // 2
    for k in range(count):
        t = (k + 0.5) / count
        if k not in (door, door + 1):
            _still_window(p, front, right, long_u, t, 0.9 * M, (high_u - 3.0 * M, high_u - 1.9 * M))
        _still_window(p, front, right, long_u, t, 0.9 * M, (1.4 * M, 2.5 * M))
    t0, t1 = door / count + 0.02, (door + 2) / count - 0.02
    _drink_amber_door(p, front, right, (t0 + 0.02, t1 - 0.02), high_u - 3.4 * M, high_u - 0.05 * M)
    _patch(p, front, right, (t0, t1), (2.9 * M, 3.8 * M), shade(TAR, 0.8))
    for k in range(6):
        s = t0 + (t1 - t0) * (0.08 + 0.15 * k)
        _bar(
            p,
            _on_wall(front, right, s, 3.35 * M),
            _on_wall(front, right, s + (t1 - t0) * 0.1, 3.35 * M),
            0.3 * M,
            shade(GILT, 0.85),
        )
    _still_window(p, left, front, wide_u, 0.5, 1 * M, (high_u - 3.0 * M, high_u - 1.8 * M))
    _patch(p, left, front, (0.4, 0.6), (0.6 * M, 2.4 * M), WHISKY)
    _gable_across(p, top, 0.55 * wide_u, STILL_SLATE, WHITEWASH)
    return top


def _still_stack(p: Painter, u: float, v: float, tall: float) -> None:
    """A slim square stack of red brick `tall` metres high on (u, v) with a whitewashed base and
    two white bands, its corbelled cap trailing grey peat smoke away to the right."""
    x, y = _drinks_at(u, v)
    stack = p.hall(x, y, 1.5 * M, 1.5 * M, tall * M, BRICK, (52, 46, 46))
    left, front, right, _ = stack
    _patch(p, left, front, (0, 1), (tall * M - 2.2 * M, tall * M), WHITEWASH)
    _patch(p, front, right, (0, 1), (tall * M - 2.2 * M, tall * M), shade(WHITEWASH, 0.78))
    for drop in (1.2, 4.0):
        _bands(p, left, front, right, drop * M, WHITEWASH, shade(WHITEWASH, 0.78))
    cap = p.hall(x, y - tall * M, 2.0 * M, 2.0 * M, 0.5 * M, shade(BRICK, 0.9), (40, 36, 36))
    cx, cy = (cap[0][0] + cap[2][0]) / 2, (cap[0][1] + cap[2][1]) / 2
    p.soft(
        [
            (cx - 0.6 * M, cy - 2.6 * M, cx + 1.4 * M, cy - 0.8 * M),
            (cx + 0.6 * M, cy - 4.4 * M, cx + 3.2 * M, cy - 2.4 * M),
            (cx + 2.4 * M, cy - 5.8 * M, cx + 5.4 * M, cy - 3.8 * M),
        ],
        (176, 178, 186),
        0.65,
        0.4,
    )


def _still_office(p: Painter, u: float, v: float) -> Top:
    """The manager's office and excise house, a whitewashed two-storey house 7 by 6 m over a
    tarred plinth: sash windows in black frames, a whisky-amber door under a little porch and a
    slate roof with a chimney at each gable."""
    high = 6.0
    top = _drinks_hall(p, u, v, 7, 6, high, WHITEWASH)
    left, front, right, _ = top
    high_u = high * M
    _drink_tarred(p, top, high_u)
    for t in (0.2, 0.8):
        for drop in ((high_u - 2.6 * M, high_u - 1.0 * M), (1.0 * M, 2.6 * M)):
            _still_window(p, left, front, 7 * M, t, 1.0 * M, drop)
    _still_window(p, left, front, 7 * M, 0.5, 1.0 * M, (1.0 * M, 2.6 * M))
    _still_window(p, front, right, 6 * M, 0.5, 1.0 * M, (1.0 * M, 2.6 * M))
    _patch(p, left, front, (0.44, 0.56), (high_u - 2.4 * M, high_u - 0.05 * M), WHISKY)
    _patch(p, left, front, (0.4, 0.6), (high_u - 2.7 * M, high_u - 2.4 * M), STILL_SLATE)
    rise = 2.6 * M
    p.gable(top, rise, STILL_SLATE, WHITEWASH)
    for t in (0.06, 0.94):
        cx, cy = _on_roof(top, rise, t, 1.0)
        p.hall(cx, cy + 0.4 * M, 0.9 * M, 1.6 * M, 1.6 * M, WHITEWASH, shade(TAR, 1.2))
    return top


def _still_people(p: Painter) -> None:
    """The distillery's people: maltmen in shirtsleeves, coopers in leather aprons, a carter and
    the exciseman in his dark uniform and peaked cap."""
    leather = (110, 76, 50)
    _figure(p, DRINKS_SITE, -9.0, 8.6, (226, 222, 210), legs=(70, 66, 62), head="cap")
    _figure(p, DRINKS_SITE, -2.4, 7.8, (90, 96, 110), head="cap", apron=leather, facing=-1)
    _figure(p, DRINKS_SITE, 2.0, -9.0, (120, 84, 60), head="cap", facing=-1)
    _figure(p, DRINKS_SITE, 6.4, -13.2, (130, 96, 70), head="cap", apron=leather)
    _figure(p, DRINKS_SITE, -13.4, -14.0, (96, 100, 80), head="cap", facing=-1)
    _figure(p, DRINKS_SITE, 14.6, -13.6, (36, 40, 54), head="top")


def mega_distillery() -> Sprite:
    """A great Highland distillery whitewashed over tarred plinths under slate, filling its cell
    round a gravel yard: two malt kilns side by side crowned with pagoda ventilators over a long
    malting range with a black board lettered in gold; a still house whose tall amber doors stand
    open on four onion-shaped copper stills, worm tubs at its end and a slim brick stack trailing
    peat smoke behind; two long bonded warehouses with numbered black doors closing the yard; the
    manager's office and excise house; a peat yard of neat stacks, pyramids of oak casks, a cart
    of barley sacks and the men at work."""
    p = Painter(66, 76, (33, 54))
    _drinks_yard(
        p,
        [
            (-16.5, 12.6),
            (14, 12.6),
            (14, 9.5),
            (17.5, 9.5),
            (17.5, -14.4),
            (-7, -14.4),
            (-16.5, -12),
        ],
        "gravel",
        41,
    )
    _drinks_yard(p, [(-24, -11), (-13, -11), (-13, -20), (-21, -20)], "earth", 42)
    _drinks_yard(p, [(12, -14), (25, -14), (25, -22), (12, -22)], "flagstones", 43, fray=0.5)
    _drinks_cast(p, (-25, -11.5), (10.5, 23), 4)
    _drinks_cast(p, (-25.5, -17.5), (-10, 8), 3)
    _drinks_cast(p, (-10, 12), (13.5, 22.5), 3.5)
    _drinks_cast(p, (19, 26), (-12, 6), 2)
    _drinks_cast(p, (-11, 9), (-22.5, -15.5), 2)
    _drinks_cast(p, (18, 24), (-20, -14), 2)
    _still_stack(p, 7.5, 24.0, 17)
    for u, v in ((-21.5, 14.0), (-14.0, 19.5)):
        _drink_kiln(p, *_drinks_at(u, v), 7, 9, WHITEWASH, STILL_SLATE, WHISKY, pagoda=True)
    _drink_still_house(p, *_drinks_at(1, 18), 22, 9, 9, 4)
    for v in (14.6, 18.8):
        _still_worm(p, *_drinks_at(14.6, v))
    _still_malt_range(p, -21.5, -1, 8, 18, 7.5)
    _cask_stack(p, *_drinks_at(-4, 7.4), (7, 6, 5))
    for u, v in ((-9.5, 3.4), (-8.7, 2.6), (-9.2, 1.6), (12.4, 8.0)):
        _cask(p, *_drinks_at(u, v), "up")
    _drink_bond(p, *_drinks_at(22.5, -3), 7, 18, 5.5, (1, 2), shaded=True)
    _cask_stack(p, *_drinks_at(9.5, 1.4), (7, 6, 5))
    _cask_stack(p, *_drinks_at(11.5, -4.0), (6, 5, 4))
    _figure(p, DRINKS_SITE, 8.0, -1.0, (36, 40, 54), head="cap")

    def barley(at: Callable[[float, float], Point]) -> None:
        for s, w in ((-1.2, -0.4), (-0.2, 0.3), (0.8, -0.4), (-0.7, 0.2), (0.3, -0.3)):
            x, y = at(s, w)
            p.blob(x - 0.5 * M, y - 0.7 * M, x + 0.5 * M, y + 0.1 * M, HESSIAN)
            p.blob(x - 0.1 * M, y - 0.5 * M, x + 0.45 * M, y, shade(HESSIAN, 0.82))

    _food_cart(p, *_drinks_at(-5, -6), 3.6, 0.5, GRAVEL_TONE, barley)
    for u, v in ((-21.5, -13.4), (-17.6, -15.6), (-20.6, -17.6)):
        _still_peat(p, *_drinks_at(u, v))
    _figure(p, DRINKS_SITE, -17.6, -13.0, (150, 110, 80), head="cap")
    _cask_stack(p, *_drinks_at(8.5, -11.6), (5, 4))
    _still_office(p, 20.5, -17.5)
    _drink_bond(p, *_drinks_at(-1, -19), 20, 7, 5.0, (3, 3))
    _still_people(p)
    return p.sprite()


# Where on the frame of the soy and miso works (soy_and_miso._sm_at) a point (u, v) of this site
# lies, so their people, pines, carts and wells stand here.
SAKE_SHIFT = 22.5
SAKE_LATTICE: RGB = (104, 76, 52)
RICE: RGB = (246, 244, 236)


def _sake_out(a: Point, b: Point, t: float, drop: float, out: float) -> Point:
    """The point `t` along the lit wall under the edge from `a` to `b`, `drop` down it and `out`
    metres out of it towards the eye."""
    x, y = _on_wall(a, b, t, drop)
    return x - out * M, y + out * M / 2


def _sake_omoya(p: Painter, u: float, v: float, length: float, depth: float) -> Top:
    """The brewer's house and shop on the street, `length` by `depth` metres and two storeys,
    7.4 m to its eaves: a ground floor of black charred boards with lattice fronts either side of
    a doorway under an indigo noren, a pent roof of kawara tiles along its front hung with a great
    green sugidama, an upper floor of white plaster with slatted mushiko windows, and a heavy
    roof of dark kawara tiles."""
    high, low = 7.4, 3.8
    top = _drinks_hall(p, u, v, length, depth, high, PLASTER)
    left, front, right, _ = top
    high_u, length_u = high * M, length * M
    for a, b, wall, tone in ((left, front, length_u, 1.0), (front, right, depth * M, 0.78)):
        _patch(p, a, b, (0, 1), (high_u - low * M, high_u), shade(CHARRED, tone))
        boards = round(wall / (0.35 * M))
        for k in range(1, boards):
            _bar(
                p,
                _on_wall(a, b, k / boards, high_u - low * M),
                _on_wall(a, b, k / boards, high_u - 0.3 * M),
                0.04 * M,
                shade(CHARRED, 1.5 * tone),
            )
        _patch(p, a, b, (0, 1), (high_u - 0.3 * M, high_u), shade(STONE, 0.8 * tone))
    door = (0.4, 0.4 + 2.4 * M / length_u)
    for span in ((0.04, door[0] - 0.04), (door[1] + 0.04, 0.96)):
        _patch(p, left, front, span, (high_u - 3.1 * M, high_u - 0.5 * M), (40, 34, 30))
        slats = round((span[1] - span[0]) * length_u / (0.16 * M))
        for k in range(slats + 1):
            s = span[0] + (span[1] - span[0]) * k / slats
            _bar(
                p,
                _on_wall(left, front, s, high_u - 3.1 * M),
                _on_wall(left, front, s, high_u - 0.5 * M),
                0.07 * M,
                SAKE_LATTICE,
            )
    _patch(p, left, front, door, (high_u - 3.2 * M, high_u - 0.3 * M), (34, 28, 26))
    _sake_noren(p, left, front, (door[0] + 0.005, door[1] - 0.005), high_u - 3.2 * M)
    count = max(2, round(length / 4))
    for k in range(count):
        t = (k + 0.5) / count
        half = 1.0 * M / length_u
        _patch(p, left, front, (t - half, t + half), (1.0 * M, 2.4 * M), shade(PLASTER, 0.82))
        for j in range(7):
            s = t - half + 2 * half * (j + 0.5) / 7
            _bar(
                p,
                _on_wall(left, front, s, 1.0 * M),
                _on_wall(left, front, s, 2.4 * M),
                0.1 * M,
                shade(PLASTER, 0.55),
            )
    _patch(p, front, right, (0.35, 0.65), (1.0 * M, 2.4 * M), shade(PLASTER, 0.6))
    z0, z1, out = high_u - (low + 0.5) * M, high_u - (low - 0.2) * M, 1.1
    pent = [
        _on_wall(left, front, 0, z0),
        _on_wall(left, front, 1, z0),
        _sake_out(left, front, 1, z1, out),
        _sake_out(left, front, 0, z1, out),
    ]
    p.polygon(pent, shade(KAWARA, 1.1))
    rows = round(length / 0.36)
    for k in range(1, rows):
        t = k / rows
        _bar(p, _on_wall(left, front, t, z0), _sake_out(left, front, t, z1, out), 0.06 * M, KAWARA)
    _bar(
        p,
        _sake_out(left, front, 0, z1 + 0.1 * M, out),
        _sake_out(left, front, 1, z1 + 0.1 * M, out),
        0.24 * M,
        shade(KAWARA, 0.6),
    )
    _sake_roof(p, top, 0.45 * depth * M)
    bx, by = _sake_out(left, front, door[1] + 0.06, z1 - 0.1 * M, out - 0.25)
    _sm_sugidama(p, bx, by, 0.7, SUGI)
    return top


def _sake_kura_vent(
    p: Painter, u: tuple[float, float], v: float, ridge: float, slope: float
) -> None:
    """A raised vent along the ridge of a kura from `u[0]` to `u[1]`, the ridge running along u at
    `v` and `ridge` metres up, its roof falling `slope` metres for every metre either side: a
    louvred box of dark boards 1.8 m wide whose walls stand down onto the roof's two slopes, under
    its own little roof of kawara tiles, steam from the rice steaming below drifting out of it."""
    (u0, u1), w, high = u, 0.9, 1.2
    foot, top = ridge - slope * w, ridge + high
    p.polygon(
        [_drinks_at(u1, v - w, foot), _drinks_at(u1, v, ridge), _drinks_at(u1, v + w, foot)]
        + [_drinks_at(u1, v + w, top), _drinks_at(u1, v - w, top)],
        shade(CHARRED, 0.8),
    )
    p.polygon(
        [_drinks_at(u0, v - w, foot), _drinks_at(u1, v - w, foot)]
        + [_drinks_at(u1, v - w, top), _drinks_at(u0, v - w, top)],
        CHARRED,
    )
    slats = round((u1 - u0) / 0.3)
    for k in range(1, slats):
        uu = u0 + (u1 - u0) * k / slats
        _bar(
            p,
            _drinks_at(uu, v - w, foot + 0.1),
            _drinks_at(uu, v - w, top - 0.1),
            0.05 * M,
            shade(CHARRED, 1.8),
        )
    vent: Top = (
        _drinks_at(u0, v - w, top),
        _drinks_at(u1, v - w, top),
        _drinks_at(u1, v + w, top),
        _drinks_at(u0, v + w, top),
    )
    _sake_roof(p, vent, 0.7 * M)
    x, y = _drinks_at((u0 + u1) / 2, v, top)
    _sm_steam(p, x + 1.2 * M, y - 0.6 * M, 4.5, random.Random(7))
    _sm_steam(p, x - 1.8 * M, y - 0.2 * M, 3.5, random.Random(8))


def _sake_mill(p: Painter, u: float, v: float, wide: float, long: float) -> None:
    """A rice-polishing water mill `wide` metres across its gable and `long` along the race: a
    house of black charred boards on a stone footing under kawara tiles, its great wooden wheel
    turning on its shaded side in a race of stone that runs from a culvert into a culvert,
    white water churning at the wheel's foot."""
    u1 = u + wide / 2
    v0, v1 = v - long / 2, v + long / 2
    r0, r1 = u1 + 0.4, u1 + 2.6
    kerb = (146, 142, 134)
    p.polygon(
        [_drinks_at(r0 - 0.4, v0 - 1), _drinks_at(r1 + 0.4, v0 - 1)]
        + [_drinks_at(r1 + 0.4, v1 + 1), _drinks_at(r0 - 0.4, v1 + 1)],
        kerb,
        shade(kerb, 0.7),
    )
    p.polygon(
        [_drinks_at(r0, v0 - 1), _drinks_at(r1, v0 - 1), _drinks_at(r1, v1 + 1)]
        + [_drinks_at(r0, v1 + 1)],
        (60, 84, 98),
    )
    p.polygon(
        [_drinks_at(r0, v0 - 1), _drinks_at(r0, v1 + 1), _drinks_at(r0 + 0.5, v1 + 1)]
        + [_drinks_at(r0 + 0.5, v0 - 1)],
        (44, 62, 74),
    )
    for k, vv in enumerate((v0 + 1.5, v - 2, v + 3.5)):
        x0, y0 = _drinks_at(r0 + 0.8 + 0.3 * k, vv)
        _bar(p, (x0, y0), (x0 + 1.2 * M, y0 - 0.6 * M), 0.1 * M, (160, 190, 200))
    for vv, sign in ((v0 - 1, 1), (v1 + 1, -1)):
        wall = p.hall(
            *_drinks_at((r0 + r1) / 2, vv + sign * 0.4),
            (r1 - r0 + 1.4) * M,
            0.8 * M,
            1.6 * M,
            kerb,
            shade(kerb, 1.1),
        )
        a, b = wall[0], wall[1]
        p.polygon(
            [_on_wall(a, b, 0.2, 1.6 * M), _on_wall(a, b, 0.8, 1.6 * M)]
            + [_on_wall(a, b, 0.8, 0.7 * M), _on_wall(a, b, 0.5, 0.35 * M)]
            + [_on_wall(a, b, 0.2, 0.7 * M)],
            (26, 30, 34),
        )
    top = _drinks_hall(p, u, v, wide, long, 5.6, CHARRED)
    left, front, right, _ = top
    for a, b, wall, tone in ((left, front, wide * M, 1.0), (front, right, long * M, 0.78)):
        _patch(p, a, b, (0, 1), (5.6 * M - 0.8 * M, 5.6 * M), shade(STONE, 0.85 * tone))
        boards = round(wall / (0.35 * M))
        for k in range(1, boards):
            _bar(
                p,
                _on_wall(a, b, k / boards, 0.2 * M),
                _on_wall(a, b, k / boards, 4.8 * M),
                0.04 * M,
                shade(CHARRED, 1.5 * tone),
            )
    _patch(p, left, front, (0.32, 0.68), (2.6 * M, 5.6 * M), (30, 26, 24))
    _patch(p, left, front, (0.36, 0.64), (2.9 * M, 5.5 * M), shade(LATTICE, 0.7))
    _bar(
        p,
        _on_wall(left, front, 0.5, 2.9 * M),
        _on_wall(left, front, 0.5, 5.5 * M),
        0.06 * M,
        shade(LATTICE, 0.45),
    )
    for t in (0.2, 0.8):
        _patch(p, front, right, (t - 0.05, t + 0.05), (1.2 * M, 2.2 * M), shade(LATTICE, 0.6))
    _gable_across(p, top, 0.5 * wide * M, KAWARA, CHARRED)
    wr, zc, wu = 2.2, 1.5, (r0 + r1) / 2

    def rim(uu: float, t: float, rr: float) -> Point:
        return _drinks_at(uu, v + rr * math.cos(t), zc + rr * math.sin(t))

    angles = [2 * math.pi * k / 32 for k in range(33)]
    wood = (128, 92, 60)
    for uu, tone in ((r0 + 0.3, 0.7), (r1 - 0.3, 1.0)):
        if tone > 0.8:
            for k in range(16):
                t = 2 * math.pi * (k + 0.3) / 16
                _bar(p, rim(r0 + 0.3, t, wr), rim(r1 - 0.3, t, wr), 0.18 * M, shade(wood, 0.85))
        for a, b in pairwise(angles):
            _bar(p, rim(uu, a, wr), rim(uu, b, wr), 0.2 * M, shade(wood, tone))
            _bar(p, rim(uu, a, wr - 0.5), rim(uu, b, wr - 0.5), 0.12 * M, shade(wood, tone))
        for k in range(8):
            t = math.pi * k / 4 + 0.2
            _bar(p, rim(uu, t, 0.2), rim(uu, t, wr - 0.5), 0.12 * M, shade(wood, tone * 0.95))
    hub = _drinks_at(wu, v, zc)
    _bar(p, _drinks_at(u1, v, zc), hub, 0.3 * M, (60, 56, 52))
    p.blob(hub[0] - 0.3 * M, hub[1] - 0.3 * M, hub[0] + 0.3 * M, hub[1] + 0.3 * M, (60, 56, 52))
    fx, fy = _drinks_at(wu, v + 0.6, -0.1)
    p.soft([(fx - 1.6 * M, fy - 0.7 * M, fx + 1.8 * M, fy + 0.5 * M)], (236, 244, 246), 0.8, 0.25)


def _sake_pine(p: Painter, u: float, v: float, high: float, rng: random.Random) -> None:
    """An old Japanese black pine `high` metres tall at (u, v), trained in the courtyard: a
    crooked dark trunk leaning out and bending back, its boughs reaching sideways and its needles
    pruned into flat clouds in tiers, dark below and lit on their upper left."""
    x, y = _drinks_at(u, v)
    p.soft([(x - 2.4 * M, y - 0.5 * M, x + 3.4 * M, y + 0.9 * M)], (20, 24, 18), 0.3, 0.4)
    bark = (78, 66, 56)
    trunk = [(x, y)]
    for k in range(1, 6):
        lean = math.sin(k * 0.9) * 0.9
        trunk.append((x + lean * M + 0.25 * k * M, y - high * k / 5.4 * M))
    for k, (a, b) in enumerate(pairwise(trunk)):
        _bar(p, a, b, (0.5 - 0.06 * k) * M, bark)
        _bar(p, (a[0] - 0.12 * M, a[1]), (b[0] - 0.12 * M, b[1]), 0.12 * M, (116, 102, 86))
    pads = []
    for k, (tx, ty) in enumerate(trunk[2:], start=2):
        for side in (-1, 1):
            if (k + side) % 3 == 0:
                continue
            reach = rng.uniform(1.4, 2.4) * M
            px, py = tx + side * reach, ty + rng.uniform(-0.2, 0.5) * M
            _bar(p, (tx, ty), (px, py), 0.16 * M, bark)
            pads.append((px, py, rng.uniform(1.3, 1.8) * M * (1.15 - 0.1 * k)))
    tx, ty = trunk[-1]
    pads.append((tx, ty - 0.4 * M, 1.5 * M))
    for px, py, s in pads:
        p.blob(px - s, py - s * 0.45, px + s, py + s * 0.4, PINE[0])
        p.blob(px - s * 0.92, py - s * 0.56, px + s * 0.72, py + s * 0.18, PINE[1])
        p.blob(px - s * 0.72, py - s * 0.56, px + s * 0.1, py - s * 0.14, PINE[2])
        for _ in range(3):
            dx = rng.uniform(-0.6, 0.5) * s
            p.blob(px + dx - 0.12 * s, py - 0.5 * s, px + dx + 0.12 * s, py - 0.3 * s, PINE[2])


def _sake_rice_mat(p: Painter, u: float, v: float) -> None:
    """A straw mat 2 m by 1.2 m laid on the ground at (u, v) with freshly steamed rice spread on it
    to cool, white and steaming faintly."""
    mat = [_drinks_at(u - 1.0, v - 0.6), _drinks_at(u + 1.0, v - 0.6)]
    mat += [_drinks_at(u + 1.0, v + 0.6), _drinks_at(u - 1.0, v + 0.6)]
    p.polygon(mat, RICE_STRAW, shade(RICE_STRAW, 0.7))
    rice = [_drinks_at(u - 0.8, v - 0.4, 0.05), _drinks_at(u + 0.8, v - 0.4, 0.05)]
    rice += [_drinks_at(u + 0.8, v + 0.4, 0.05), _drinks_at(u - 0.8, v + 0.4, 0.05)]
    p.polygon(rice, RICE)
    for k in range(5):
        x, y = _drinks_at(u - 0.6 + 0.3 * k, v + (0.2 if k % 2 else -0.15), 0.06)
        p.blob(x - 0.12 * M, y - 0.05 * M, x + 0.12 * M, y + 0.05 * M, shade(RICE, 0.88))
    x, y = _drinks_at(u, v, 0.2)
    p.soft([(x - 0.8 * M, y - 1.2 * M, x + 0.9 * M, y - 0.2 * M)], (250, 250, 248), 0.4, 0.3)


def _sake_people(p: Painter) -> None:
    """The brewery's people, in short indigo and brown coats with white cloths tied round their
    heads or straw hats: carrying rice, rolling a komodaru, at the vats and at the shop door."""
    s = SAKE_SHIFT
    for u, v, coat, head, bend in (
        (-6.0, 6.8, (40, 54, 92), "band", 0.3),
        (2.0, 1.6, (120, 92, 66), "band", 0.0),
        (-10.6, -3.0, (40, 54, 92), "hat", 0.0),
        (9.4, -7.6, (60, 64, 70), "band", 0.4),
        (13.0, -14.0, (40, 54, 92), "band", 0.0),
        (-1.4, -2.6, (40, 54, 92), "band", 0.5),
        (-14.0, -12.6, (120, 92, 66), "band", 0.0),
    ):
        _sm_person(p, u + s, v + s, coat, head, bend)


def mega_sake_brewery() -> Sprite:
    """A great sake brewery of white kura round a gravel courtyard, filling its cell: across its
    back a great kura two rows of windows high of white plaster over a namako base under heavy
    kawara, steam from the rice steaming drifting from the vent along its ridge; along one side
    two more kura; on the street the brewer's house and shop of black charred boards and white
    plaster, an indigo noren over its door and a great green sugidama hung from its pent roof; a
    rice-polishing water mill with its wheel turning in a stone race; in the courtyard stepped
    pyramids of red-labelled komodaru, piles of rice bales, a handcart of bales, an old pine and
    a well, and great cedar vats drying on their sides."""
    s = SAKE_SHIFT
    p = Painter(66, 76, (33, 54))
    _drinks_yard(
        p,
        [
            (-13, 13.6),
            (14, 13.6),
            (16, 9),
            (16, -14.8),
            (8, -14.8),
            (-12, -14.8),
            (-12, 1.5),
            (-13, 1.5),
        ],
        "gravel",
        51,
    )
    _drinks_yard(p, [(9, -15), (24, -15), (24, -21), (9, -21)], "gravel", 52, fray=0.6)
    _drinks_cast(p, (-13, 13), (14, 23), 4)
    _drinks_cast(p, (-25, -13), (2.75, 10.25), 2.5)
    _drinks_cast(p, (-25, -13), (-9.25, -1.75), 2.5)
    _drinks_cast(p, (17.5, 27), (-8, 8), 2)
    _drinks_cast(p, (-11, 7), (-22.5, -15.5), 2.5)
    kura = _drink_kura(p, *_drinks_at(0, 18.5), 26, 9, 10)
    _sake_kura_vent(p, (-4, 4), 18.5, 10 + 0.45 * 9, 0.9)
    _sm_sugidama(p, *_on_wall(kura[0], kura[1], 0.62, 0.2 * M), 0.55, SUGI)
    _drink_kura(p, *_drinks_at(-19, 6.5), 12, 7.5, 7.5, door=False)
    _sake_pine(p, -10.6, 10.6, 8.0, random.Random(5))
    _drink_komodaru(p, *_drinks_at(-2, 11.2), (8, 7, 6, 5))
    _drink_bales(p, *_drinks_at(8, 11.0), (6, 5, 4, 3))
    _drink_kura(p, *_drinks_at(-19, -5.5), 12, 7.5, 7)
    _sake_mill(p, 20.5, 0, 7, 14)
    _drink_komodaru(p, *_drinks_at(4, 3.0), (6, 5, 4))

    def bales(z: float) -> None:
        for k, (uu, vv) in enumerate(((0.3, 0.3), (1.2, 0.3), (0.75, 0.9))):
            x, y = _drinks_at(5.6 + uu, -6 + vv, z + 0.3 * (k // 2))
            _drink_drum(p, x, y, 0.9, 0.3, RICE_STRAW, (0.25, -0.25), shade(RICE_STRAW, 0.6), False)

    _sm_handcart(p, 5.6 + s, -6 + s, bales)
    _drink_bales(p, *_drinks_at(-11, -10.4), (5, 4, 3))
    for uu, vv in ((-4.0, -1.0), (-1.4, -3.6), (-4.0, -4.6)):
        _sake_rice_mat(p, uu, vv)
    _drink_komodaru(p, *_drinks_at(9.0, -2.0), (5, 4))
    _sm_well(p, 10.5 + s, -11.5 + s)
    _sake_people(p)
    for u in (13.6, 17.2, 20.8):
        _drink_drum(p, *_drinks_at(u, -17.4), 2.2, 1.2, CEDAR, (0.7, -0.7), BAMBOO, True)
    _sake_omoya(p, -2, -19, 18, 7)
    _cask_straw_stack(p, *_drinks_at(1.2, -24.4), 4)
    _sm_person(p, -4.2 + s, -24.6 + s, (40, 54, 92), "band", 0.0)
    return p.sprite()
