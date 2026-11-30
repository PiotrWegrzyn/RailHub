"""Whole-hex mega works of the food trades: the great cannery quarter, the meat-packing quarter
and the great smoked-meats works, each filling its cell with the ranges, yards, sidings and life
of a landmark of its trade grown out of its big one."""

import math
from collections.abc import Callable

import numpy as np

from railroads.ui.pixel.art import grounds
from railroads.ui.pixel.art.bakeries import _figure
from railroads.ui.pixel.art.commerce import _lamp_post
from railroads.ui.pixel.art.crafts import (
    HAM,
    SAUSAGE,
    _craft_casement,
    _craft_log_pile,
    _craft_pig_sign,
    _craft_smokehouse,
    _craft_sty,
)
from railroads.ui.pixel.art.grand_food import (
    COPING,
    PUDDLE,
    STEER,
    STRAW,
    _craft_butcher_house,
    _craft_curing_hall,
    _craft_pig_gate,
    _craft_street_wall,
    _food_belt,
    _food_can_shop,
    _food_fruit,
    _food_gable_hall,
    _food_heap,
    _food_office,
    _food_van,
    _meat_cold_store,
    _meat_dock,
    _meat_hall,
    _meat_office,
    _meat_van,
)
from railroads.ui.pixel.art.homes import Frame
from railroads.ui.pixel.art.industry import (
    DRESSING,
    FOOD_APPLE,
    FOOD_BRICK,
    FOOD_CHERRY,
    FOOD_CREAM,
    FOOD_GREEN,
    FOOD_GREEN_APPLE,
    FOOD_PEACH,
    FOOD_SETTS,
    FOOD_TOMATO,
    MILL_GLASS,
    MILL_SLATE,
    _butcher_sign,
    _food_basket,
    _food_cart,
    _food_cases,
    _food_retort,
    _food_tank,
    _food_tinplate,
    _food_wheel,
    _meat_wagon,
    _round_head,
    _sugar_siding,
    _sugar_wagon,
    _works_siding,
)
from railroads.ui.pixel.art.painter import (
    BRICK,
    RGB,
    STONE,
    TIMBER,
    WINDOW,
    Painter,
    Point,
    Sprite,
    fineness,
    shade,
)
from railroads.ui.pixel.art.parts import (
    BEAST,
    METRE,
    SCALE,
    _bar,
    _fence,
    _gable_across,
    _legs,
    _on_wall,
    _patch,
    _pig,
    _ridge,
)
from railroads.ui.pixel.art.tank_works import _tank_clip

M = METRE

# The line a whole-hex works' foot stays inside, in painter units from the cell's middle: 0.8 of
# the way to each edge (railroads.ui.pixel.scenery.FOOT_REACH) of a cell 32 pixels wide at R1.
MF_HALF = 16 / SCALE * 0.8
MF_TOP = MF_HALF / math.sqrt(3)

# The ground of the cell in metres from its middle as it shows on the screen.
MF = Frame(0, 0)

type Ground = list[tuple[float, float]]


def _mf_hex(inset: float = 0.0) -> Ground:
    """The corners (u, v) in metres of the hexagon a whole-hex works' foot stays inside, `inset`
    metres further in from its edges: back, right top, right bottom, front, left bottom and left
    top."""
    half, top = MF_HALF - inset * M * 1.15, MF_TOP - inset * M * 0.66
    corners = [
        (0, -top),
        (half, -top / 2),
        (half, top / 2),
        (0, top),
        (-half, top / 2),
        (-half, -top / 2),
    ]
    return [((x / M + 2 * y / M) / 2, (x / M - 2 * y / M) / 2) for x, y in corners]


def _mf_lay(p: Painter, shape: Ground, surface: str, seed: int, fray: float = 0.9) -> None:
    """Lays `surface` over the ground inside `shape`, corners (u, v) in metres from the cell's
    middle, cut to the cell a little inside the line the works' foot stays within."""
    cut = _tank_clip(shape, _mf_hex(fray + 0.4))
    if len(cut) >= 3:
        grounds.lay(p, [MF.at(u, v) for u, v in cut], surface, fray=fray, seed=seed)


def _mf_layer(p: Painter) -> Painter:
    """A clear canvas the size of `p`, drawn at the same place, to be laid over it."""
    k = fineness()
    return Painter(p.image.width / k, p.image.height / k, (p.anchor[0] / k, p.anchor[1] / k))


def _mf_meat_wagon(p: Painter, u: float, v: float) -> None:
    """A white meat wagon (industry._meat_wagon) standing at (u, v), drawn on a layer of its own
    and laid over the site, so its soft shadow darkens the yard under it rather than cutting
    through it to the grass."""
    layer = _mf_layer(p)
    _meat_wagon(layer, *MF.at(u, v))
    p.image.alpha_composite(layer.image)


# The cannery's boiler chimney, a brighter red than its brick so the shaft stands out against it.
CAN_CHIMNEY: RGB = (170, 78, 54)


def _can_chimney(p: Painter, u: float, v: float, tall: float) -> None:
    """The cannery's boiler chimney, a round shaft of red brick `tall` metres high on (u, v): a
    square pedestal with a cream plinth and cornice, the shaft tapering from 2.6 m to 1.7 m,
    banded in cream every few metres, and a corbelled cream cap over a dark mouth, smoking
    thinly."""
    x, y = MF.at(u, v)
    base = p.hall(x, y, 3.4 * M, 3.4 * M, 4.2 * M, CAN_CHIMNEY, shade(FOOD_CREAM, 0.9))
    left, front, right, _ = base
    for a, b, tone in ((left, front, 1.0), (front, right, 0.78)):
        _bar(
            p,
            _on_wall(a, b, 0, 0.3 * M),
            _on_wall(a, b, 1, 0.3 * M),
            0.6 * M,
            shade(FOOD_CREAM, tone),
        )
        _bar(
            p,
            _on_wall(a, b, 0, 4.0 * M),
            _on_wall(a, b, 1, 4.0 * M),
            0.5 * M,
            shade(FOOD_BRICK, tone * 0.8),
        )
    cy = (front[1] + base[3][1]) / 2
    cx = (left[0] + right[0]) / 2
    foot, head = 2.6 * M / 2, 1.7 * M / 2
    top = cy - (tall - 4.2) * M
    steps = 24
    for k in range(steps):
        z0, z1 = k / steps, (k + 1) / steps
        r0, r1 = foot + (head - foot) * z0, foot + (head - foot) * z1
        y0, y1 = cy - (tall - 4.2) * M * z0, cy - (tall - 4.2) * M * z1
        band = k % 6 == 5
        colour = FOOD_CREAM if band else CAN_CHIMNEY
        p.polygon([(cx - r0, y0), (cx + r0, y0), (cx + r1, y1), (cx - r1, y1)], colour)
        p.polygon(
            [(cx + r0 * 0.25, y0), (cx + r0, y0), (cx + r1, y1), (cx + r1 * 0.25, y1)],
            shade(colour, 0.78),
        )
        p.polygon(
            [(cx - r0, y0), (cx - r0 * 0.55, y0), (cx - r1 * 0.55, y1), (cx - r1, y1)],
            shade(colour, 1.08),
        )
    for k in range(3):
        r = head + (0.15 + 0.12 * k) * M
        yk = top - k * 0.25 * M
        p.polygon(
            [(cx - r, yk), (cx + r, yk), (cx + r, yk - 0.3 * M), (cx - r, yk - 0.3 * M)],
            shade(FOOD_CREAM, 0.95 - 0.05 * k),
        )
    rim = top - 0.75 * M
    p.ellipse(
        cx - head - 0.35 * M,
        rim - 0.35 * M,
        cx + head + 0.35 * M,
        rim + 0.35 * M,
        shade(FOOD_CREAM, 1.05),
    )
    p.ellipse(cx - head, rim - 0.22 * M, cx + head, rim + 0.22 * M, (40, 34, 32))
    p.soft(
        [
            (
                cx + (dx - r) * M,
                rim + (dy - 0.8 * r) * M,
                cx + (dx + r) * M,
                rim + (dy + 0.8 * r) * M,
            )
            for dx, dy, r in ((0.3, -1.2, 0.8), (1.2, -2.6, 1.1), (2.6, -4.0, 1.3))
        ],
        (206, 204, 200),
        0.7,
        0.3,
    )


# The cannery's people: cannery girls in coloured frocks and white caps, carters, a foreman.
CAN_FROCKS: tuple[RGB, ...] = ((82, 96, 138), (120, 70, 74), (92, 104, 88), (70, 74, 96))
CAN_CAP: RGB = (240, 238, 230)
CAN_COAT: RGB = (96, 80, 62)


def _can_people(p: Painter, spots: list[tuple[float, float, str]]) -> None:
    """Cannery hands at (u, v), drawn on a layer of their own so their shadows darken the yard:
    'girl' a cannery girl in a coloured frock and a white cap, 'carter' a carter in a brown coat
    and cap, 'foreman' a foreman in a dark coat and top hat."""
    layer = _mf_layer(p)
    for k, (u, v, kind) in enumerate(spots):
        facing = 1 if k % 2 else -1
        if kind == "girl":
            _figure(
                layer,
                MF,
                u,
                v,
                CAN_FROCKS[k % len(CAN_FROCKS)],
                skirt=True,
                head="bonnet",
                hat=CAN_CAP,
                facing=facing,
                tall=1.6,
            )
        elif kind == "carter":
            _figure(layer, MF, u, v, CAN_COAT, head="cap", hat=(60, 52, 44), facing=facing)
        else:
            _figure(layer, MF, u, v, (44, 44, 50), head="top", facing=facing)
    p.image.alpha_composite(layer.image)


CAN_BOARDS: RGB = (150, 112, 78)
CAN_OXIDE: RGB = (150, 74, 56)


def _can_sorting_shed(p: Painter, u0: float, v0: float, long: float, deep: float) -> None:
    """The open fruit-sorting shed, `long` metres along the lit walls from (u0, v0) and `deep`
    back: a boarded back wall and right end, a lean-to roof of corrugated iron on timber posts
    open to the yard, and under it two long trestle tables heaped with apples, peaches and
    cherries where cannery girls sort the fruit, baskets at their feet."""
    u1, v1 = u0 + long, v0 + deep
    low, high = 3.9, 4.6
    p.polygon(
        [MF.at(u0, v1, 0), MF.at(u1, v1, 0), MF.at(u1, v1, high), MF.at(u0, v1, high)],
        CAN_BOARDS,
        shade(CAN_BOARDS, 0.6),
    )
    for s in np.arange(u0 + 0.5, u1, 0.5):
        _bar(p, MF.at(s, v1, 0), MF.at(s, v1, high), 0.04 * M, shade(CAN_BOARDS, 0.8))
    for k, (vt, loads) in enumerate(
        (
            (v0 + deep * 0.62, (FOOD_APPLE, FOOD_GREEN_APPLE)),
            (v0 + deep * 0.3, (FOOD_PEACH, FOOD_CHERRY)),
        )
    ):
        a0, a1 = u0 + 1.2, u1 - 1.2
        for s in np.arange(a0 + 0.3, a1, 2.4):
            for dv in (-0.35, 0.35):
                _bar(p, MF.at(s, vt + dv, 0), MF.at(s, vt + dv, 0.85), 0.1 * M, shade(TIMBER, 0.6))
        p.polygon(
            [
                MF.at(a0, vt - 0.5, 0.85),
                MF.at(a1, vt - 0.5, 0.85),
                MF.at(a1, vt + 0.5, 0.85),
                MF.at(a0, vt + 0.5, 0.85),
            ],
            shade(TIMBER, 1.1),
        )
        p.polygon(
            [
                MF.at(a0, vt - 0.5, 0.85),
                MF.at(a1, vt - 0.5, 0.85),
                MF.at(a1, vt - 0.5, 0.7),
                MF.at(a0, vt - 0.5, 0.7),
            ],
            shade(TIMBER, 0.75),
        )
        n = 0
        for s in np.arange(a0 + 0.25, a1 - 0.1, 0.32):
            for dv in (-0.25, 0.05, 0.3):
                colour = loads[n % len(loads)]
                n += 1
                cx, cy = MF.at(s + dv * 0.3, vt + dv, 0.95)
                p.blob(
                    cx - 0.17 * M,
                    cy - 0.13 * M,
                    cx + 0.17 * M,
                    cy + 0.12 * M,
                    shade(colour, 0.9 if n % 3 else 1.1),
                )
        for j, s in enumerate(np.arange(a0 + 1.0, a1, 2.6)):
            _can_people(p, [(s, vt - 1.0, "girl")] if (j + k) % 3 else [])
            if (j + k) % 2:
                _food_basket(p, *MF.at(s + 0.9, vt - 1.1), loads[j % len(loads)])
    for s in np.arange(u0, u1 + 0.1, long / round(long / 4)):
        _bar(p, MF.at(s, v0, 0), MF.at(s, v0, low), 0.18 * M, shade(TIMBER, 0.75))
    end = [MF.at(u1, v0, 0), MF.at(u1, v1, 0), MF.at(u1, v1, high), MF.at(u1, v0, low)]
    p.polygon(end, shade(CAN_BOARDS, 0.78), shade(CAN_BOARDS, 0.5))
    for s in np.arange(v0 + 0.5, v1, 0.5):
        _bar(
            p,
            MF.at(u1, s, 0),
            MF.at(u1, s, low + (high - low) * (s - v0) / deep),
            0.04 * M,
            shade(CAN_BOARDS, 0.62),
        )
    roof = [
        MF.at(u0 - 0.4, v0 - 0.6, low - 0.15),
        MF.at(u1 + 0.4, v0 - 0.6, low - 0.15),
        MF.at(u1 + 0.4, v1 + 0.2, high + 0.05),
        MF.at(u0 - 0.4, v1 + 0.2, high + 0.05),
    ]
    p.polygon(roof, CAN_OXIDE, shade(CAN_OXIDE, 0.6))
    for s in np.arange(u0 - 0.2, u1 + 0.3, 0.35):
        _bar(
            p,
            MF.at(s, v0 - 0.6, low - 0.15),
            MF.at(s, v1 + 0.2, high + 0.05),
            0.06 * M,
            shade(CAN_OXIDE, 0.82),
        )
    p.polygon(
        [
            roof[0],
            roof[1],
            MF.at(u1 + 0.4, v0 - 0.6, low - 0.35),
            MF.at(u0 - 0.4, v0 - 0.6, low - 0.35),
        ],
        shade(CAN_OXIDE, 0.7),
    )


CAN_LUG: RGB = (196, 160, 112)


def _can_lugs(
    p: Painter, u: float, v: float, size: tuple[int, int, int], loads: tuple[RGB, ...]
) -> None:
    """A stack of slatted fruit boxes 0.6 by 0.45 m and 0.3 m high on (u, v), `size` boxes along
    the lit walls, back and up, those on top heaped with fruit in `loads` by turns."""
    cols, rows, layers = size
    boxes = [(i, j, k) for k in range(layers) for j in range(rows) for i in range(cols)]
    boxes.sort(key=lambda b: (b[2], b[0] - b[1]))
    for i, j, k in boxes:
        cu, cv = u + i * 0.62, v + j * 0.47
        top = p.hall(
            *MF.at(cu, cv, k * 0.3), 0.6 * M, 0.45 * M, 0.3 * M, CAN_LUG, shade(CAN_LUG, 0.7)
        )
        left, front, right, back = top
        for a, b, tone in ((left, front, 0.8), (front, right, 0.6)):
            _bar(
                p,
                _on_wall(a, b, 0, 0.15 * M),
                _on_wall(a, b, 1, 0.15 * M),
                0.05 * M,
                shade(CAN_LUG, tone),
            )
        if k == layers - 1:
            colour = loads[(i + j) % len(loads)]
            for f in (0.3, 0.7):
                cx, cy = _on_wall(
                    _on_wall(left, back, 0.5, 0), _on_wall(front, right, 0.5, 0), f, 0
                )
                p.blob(cx - 0.17 * M, cy - 0.14 * M, cx + 0.17 * M, cy + 0.08 * M, colour)
                p.blob(cx - 0.1 * M, cy - 0.13 * M, cx, cy - 0.05 * M, shade(colour, 1.25))


def _can_pump_house(p: Painter, u: float, v: float) -> None:
    """The little pump house at the foot of the water tower, 3.6 by 3 m and 3 m to its eaves on
    (u, v): red brick with a cream band and quoins, a green door, a round-headed window and a
    slate roof with a vent pipe running up to the tank."""
    high = 3.0 * M
    top = p.hall(*MF.at(u, v), 3.6 * M, 3.0 * M, high, FOOD_BRICK, None)
    left, front, right, _ = top
    for a, b, tone in ((left, front, 1.0), (front, right, 0.78)):
        _bar(
            p,
            _on_wall(a, b, 0, high - 0.3 * M),
            _on_wall(a, b, 1, high - 0.3 * M),
            0.25 * M,
            shade(FOOD_CREAM, tone),
        )
        _bar(
            p,
            _on_wall(a, b, 0, 0.15 * M),
            _on_wall(a, b, 1, 0.15 * M),
            0.3 * M,
            shade(FOOD_BRICK, 0.8 * tone),
        )
    _patch(p, left, front, (0.56, 0.84), (0.7 * M, high), FOOD_GREEN)
    _patch(p, left, front, (0.16, 0.38), (0.8 * M, 2.0 * M), shade(FOOD_CREAM, 0.9))
    _patch(p, left, front, (0.19, 0.35), (0.9 * M, 1.95 * M), (120, 150, 170))
    p.gable(top, 1.2 * M, (88, 90, 100), FOOD_BRICK)
    px, py = _on_wall(right, front, 0.4, 0)
    _bar(p, (px, py - 1.2 * M), (px, py - 3.0 * M), 0.2 * M, (64, 70, 80))


def _can_case_load(p: Painter) -> Callable[[Callable[[float, float], Point]], None]:
    """A cart's load of cases of tins on its bed."""

    def load(on_bed: Callable[[float, float], Point]) -> None:
        for s, rows in ((-1.2, (2, 1)), (0.2, (2,))):
            _food_cases(p, *on_bed(s, 0.4), rows, 1)

    return load


def mega_food_plant() -> Sprite:
    """A great cannery quarter filling its cell: three tall cream canning halls side by side turn
    their coped gables to a loading dock, the middle one tallest and bearing the company's name;
    on the left the company's three-storey office with its long name board and a gilt clock
    turret, and behind them the boiler chimney of red brick banded in cream. A belt brings tins
    out of the middle hall to the dock, where cases of labelled tins wait for the vans on the
    siding beside wagons of fruit just come in. Before them the brick tin shop under its north
    lights makes the cans, bundles of bright tinplate stacked at its door, a battery of four steel
    retorts steams in the yard, and farm carts tip fruit out in heaps where cannery girls sort it
    into baskets; on the right towers the works' landmark, the water tank on its steel trestle
    made and painted like a giant tin can."""
    p = Painter(70, 72, (35, 52))

    def fruit(on_bed: Callable[[float, float], Point]) -> None:
        _food_fruit(p, on_bed, (FOOD_PEACH, FOOD_APPLE, FOOD_GREEN_APPLE))

    def tomatoes(on_bed: Callable[[float, float], Point]) -> None:
        _food_fruit(p, on_bed, (FOOD_TOMATO, FOOD_CHERRY, FOOD_TOMATO))

    _mf_lay(p, [(-18, 0), (-18, 7.5), (17, 7.5), (29, 3), (29, -3), (-18, -3)], "setts", 41)
    _mf_lay(p, [(-31, -13), (-15, -13), (-15, 0), (-31, 0)], "flagstones", 42)
    _mf_lay(p, [(-15, -28), (2, -28), (2, -13), (-15, -13)], "setts", 43, fray=0.6)
    _mf_lay(p, [(2, -25), (25, -25), (27, -14), (27, -3), (2, -3)], "earth", 44)
    _mf_lay(p, [(2.5, -16.5), (11.5, -16.5), (11.5, -4.5), (2.5, -4.5)], "setts", 45, fray=0.4)
    _mf_lay(p, [(21, 3), (28, 3), (28, 11), (21, 11)], "gravel", 46, fray=0.5)
    _can_chimney(p, -23.5, 12.5, 28)
    halls = ((-12.5, 9.0, False), (-1.0, 11.5, True), (10.5, 9.0, False))
    for u, high, sign in halls:
        _food_gable_hall(p, *MF.at(u, 15.6), 11, 18, high, sign)
    _food_office(p, *MF.at(-23.0, -6.0), 11.4, 9)
    _food_tank(p, *MF.at(24.5, 8.5), 1.5, 15)
    dock = p.hall(
        *MF.at(-1.0, 5.4), 34 * M, 2.4 * M, 1.1 * M, shade(FOOD_BRICK, 0.9), shade(TIMBER, 1.15)
    )
    for s in np.linspace(0.02, 0.98, 34):
        _bar(
            p,
            _on_wall(dock[0], dock[3], s, 0),
            _on_wall(dock[1], dock[2], s, 0),
            0.05 * M,
            shade(TIMBER, 0.85),
        )
    for u, rows, first in (
        (-15.5, (3, 2, 1), 0),
        (-9.0, (2, 1), 1),
        (4.0, (3, 2), 2),
        (10.5, (2, 2, 1), 0),
    ):
        _food_cases(p, *MF.at(u, 5.2, 1.1), rows, first)
    _food_belt(p, MF.at, (-1.0, 7.5, 7.0), (-1.0, 4.9, 4.2))
    _can_pump_house(p, 25.0, 4.5)
    _sugar_siding(p, MF.at(-16, 1.5), MF.at(27, 1.5))
    _sugar_wagon(p, *MF.at(-11.5, 1.5), (FOOD_APPLE, FOOD_GREEN_APPLE))
    _food_van(p, *MF.at(-3.0, 1.5))
    _food_van(p, *MF.at(5.0, 1.5))
    _sugar_wagon(p, *MF.at(13.0, 1.5), (FOOD_PEACH, FOOD_CHERRY))
    _food_cart(p, *MF.at(-22.5, -13.5), 3.4, 0.5, FOOD_SETTS, _can_case_load(p))
    _can_people(p, [(-17.6, -11.6, "carter"), (-20.5, -11.0, "foreman")])
    for k, v in enumerate((-6.0, -9.0, -12.0, -15.0)):
        _food_retort(p, *MF.at(4.0, v), 6, 0.9, k % 2 == 0)
    _food_cart(p, *MF.at(16.5, -4.5), 3.4, 0.5, FOOD_SETTS, fruit)
    _can_lugs(p, 20.0, -7.5, (4, 3, 3), (FOOD_APPLE, FOOD_GREEN_APPLE))
    _can_lugs(p, 23.0, -6.5, (3, 2, 2), (FOOD_PEACH,))
    _food_can_shop(p, *MF.at(-7.5, -20.0), 14, 10)
    for u, v, load in (
        (13.0, -12.5, FOOD_CHERRY),
        (19.0, -14.0, FOOD_PEACH),
        (23.5, -10.5, FOOD_TOMATO),
    ):
        _food_basket(p, *MF.at(u, v), load)
    for u, v, r, colours in (
        (15.5, -10.5, 1.8, (FOOD_APPLE, FOOD_GREEN_APPLE)),
        (21.0, -12.5, 1.4, (FOOD_PEACH,)),
    ):
        _food_heap(p, *MF.at(u, v), r, colours)
    _can_lugs(p, 10.5, -17.0, (3, 2, 4), (FOOD_CHERRY, FOOD_APPLE))
    _can_people(
        p,
        [
            (14.0, -12.0, "girl"),
            (18.2, -11.0, "girl"),
            (10.2, -13.5, "foreman"),
            (14.5, -3.0, "carter"),
            (19.0, -9.0, "girl"),
        ],
    )
    for u, v, n in ((1.5, -22.5, 3), (3.8, -21.5, 2), (0.6, -25.0, 2)):
        _food_tinplate(p, *MF.at(u, v), n)
    _can_sorting_shed(p, 8.5, -22.5, 13.5, 4.6)
    _food_cart(p, *MF.at(-1.0, -27.0), 3.4, 0.5, FOOD_SETTS, tomatoes)
    return p.sprite()


# The meat works' people: butchers in white smocks and blue aprons under straw boaters, drovers.
MEAT_SMOCK: RGB = (236, 234, 226)
MEAT_APRON: RGB = (70, 92, 150)
MEAT_BOATER: RGB = (222, 200, 140)
MEAT_DROVER: RGB = (104, 84, 60)
MEAT_STACK: RGB = (128, 58, 48)
MEAT_HIDE: RGB = (118, 76, 50)
MEAT_SALT: RGB = (232, 228, 214)
MEAT_TALLOW: RGB = (214, 196, 150)
MEAT_MUD_SHADOW: RGB = (70, 58, 44)
MEAT_CATTLE_VAN: RGB = (140, 70, 50)


def _meat_steer(p: Painter, x: float, y: float, facing: int) -> None:
    """A brown steer standing at (x, y), drawn twice its size (BEAST) like every farm animal: 2.4
    m long and 1.4 m to the shoulder on four legs, a darker patch on its hide, a pale muzzle and
    short horns, over a soft shadow of trampled mud; facing left, or right with `facing` 1."""
    m, f = BEAST, facing
    hide, patch = STEER
    half, high, belly = 0.95 * m, 1.4 * m, 0.7 * m
    p.soft(
        [(x - 1.25 * half, y - 0.22 * m, x + 1.25 * half, y + 0.3 * m)], MEAT_MUD_SHADOW, 0.6, 0.15
    )
    _legs(p, x, y, half, belly, m, shade(hide, 0.55))
    p.blob(x - half, y - high, x + half, y - belly + 0.12 * m, hide)
    p.blob(
        x - 0.9 * half, y - belly - 0.3 * m, x + 0.9 * half, y - belly + 0.12 * m, shade(hide, 0.8)
    )
    p.blob(
        x - 0.8 * half, y - high + 0.02 * m, x + 0.5 * half, y - high + 0.3 * m, shade(hide, 1.12)
    )
    p.blob(x - 0.1 * m, y - high + 0.15 * m, x + 0.55 * m, y - belly - 0.05 * m, patch)
    hx = x + f * (half + 0.22 * m)
    p.blob(hx - 0.3 * m, y - high - 0.08 * m, hx + 0.3 * m, y - high + 0.5 * m, hide)
    p.blob(
        hx + f * 0.12 * m - 0.17 * m,
        y - high + 0.26 * m,
        hx + f * 0.12 * m + 0.17 * m,
        y - high + 0.52 * m,
        (214, 176, 164),
    )
    for side in (-0.2, 0.2):
        _bar(
            p,
            (hx + side * m, y - high - 0.02 * m),
            (hx + side * 1.5 * m, y - high - 0.2 * m),
            0.07 * m,
            (236, 226, 200),
        )
    tail = x - f * half
    _bar(
        p,
        (tail, y - high + 0.15 * m),
        (tail - f * 0.12 * m, y - belly - 0.1 * m),
        0.08 * m,
        shade(hide, 0.6),
    )


def _meat_at(x: float, y: float, s: float, w: float, z: float) -> Point:
    """The point `s` m along the lit walls, `w` m back and `z` m up from (x, y)."""
    return x + (s + w) * M, y + (s - w) * M / 2 - z * M


def _meat_cattle_wagon(p: Painter, x: float, y: float) -> None:
    """A cattle wagon 6.5 m long on the siding at (x, y) along the lit walls: slatted timber sides
    painted red oxide with the gaps dark between, a steer's head showing through them, a curved
    roof, and four spoked wheels on a dark underframe."""
    for s in (-2.0, 2.0):
        _food_wheel(p, *_meat_at(x, y, s, 0.72, 0.48), 0.48 * M, (70, 66, 66))
    p.hall(*_meat_at(x, y, 0, 0, 0.75), 6.5 * M, 2.3 * M, 0.25 * M, (44, 42, 44), None)
    body = p.hall(*_meat_at(x, y, 0, 0, 1.0), 6.5 * M, 2.4 * M, 2.2 * M, MEAT_CATTLE_VAN, None)
    left, front, right, _ = body
    for a, b, tone in ((left, front, 1.0), (front, right, 0.78)):
        for z in np.arange(0.55, 2.0, 0.42):
            _bar(
                p,
                _on_wall(a, b, 0.03, z * M),
                _on_wall(a, b, 0.97, z * M),
                0.14 * M,
                shade((40, 30, 28), tone),
            )
    for t in (0.02, 0.5, 0.98):
        _bar(
            p,
            _on_wall(left, front, t, 0),
            _on_wall(left, front, t, 2.2 * M),
            0.16 * M,
            shade(MEAT_CATTLE_VAN, 0.6),
        )
    hx, hy = _on_wall(left, front, 0.3, 1.1 * M)
    p.blob(hx - 0.3 * M, hy - 0.2 * M, hx + 0.3 * M, hy + 0.25 * M, STEER[0])
    _bar(
        p,
        _on_wall(left, front, 0.04, 2.2 * M),
        _on_wall(left, front, 0.96, 2.2 * M),
        0.12 * M,
        (238, 236, 228),
    )
    p.gable(body, 0.4 * M, (150, 148, 144), MEAT_CATTLE_VAN)
    for s in (-2.0, 2.0):
        _food_wheel(p, *_meat_at(x, y, s, -0.85, 0.48), 0.48 * M, (70, 66, 66))


def _meat_lairage(p: Painter, u0: float, v0: float, pens: int, beasts: tuple[int, ...]) -> None:
    """Cattle lairs from (u0, v0): a row of `pens` fenced pens 6 m square along the lit walls,
    trampled to mud and strewn with straw, a water trough in each, `beasts` brown steers standing
    in each pen in turn, under a long open lair roof on posts along their backs."""

    def at(u: float, v: float) -> Point:
        return MF.at(u0 + u, v0 + v)

    width = pens * 6
    grounds.lay(p, [at(0, 0), at(width, 0), at(width, 8), at(0, 8)], "mud", fray=0.5, seed=57)
    for k in range(pens * 3):
        u, v = 1 + (k * 2.3) % (width - 1.5), 1.2 + (k * 1.7) % 4.6
        sx, sy = at(u, v)
        p.soft([(sx - 0.8 * M, sy - 0.4 * M, sx + 0.8 * M, sy + 0.4 * M)], STRAW, 0.6, 0.1)
    roof_lo, roof_hi = 2.6 * M, 3.4 * M
    for u in range(0, width + 1, 3):
        bx, by = at(u, 8)
        _bar(p, (bx, by), (bx, by - roof_hi), 0.18 * M, shade(TIMBER, 0.7))
    for k in range(pens + 1):
        _fence(p, at(k * 6, 6), at(k * 6, 0), 1.3 * M)
    _fence(p, at(0, 6), at(width, 6), 1.3 * M)
    for k in range(pens):
        tx, ty = at(k * 6 + 3, 5.2)
        trough = p.hall(tx, ty, 2.4 * M, 0.7 * M, 0.6 * M, shade(TIMBER, 0.85), PUDDLE)
        _bar(
            p,
            _on_wall(trough[3], trough[2], 0.2, 0),
            _on_wall(trough[3], trough[2], 0.6, 0),
            0.06 * M,
            shade(PUDDLE, 1.4),
        )
        for j in range(beasts[k % len(beasts)]):
            cx, cy = at(k * 6 + 1.8 + 2.4 * j, 2.4 + 1.4 * (j % 2))
            _meat_steer(p, cx, cy, 1 if (j + k) % 2 else -1)
    for u in range(0, width + 1, 3):
        fx, fy = at(u, 6)
        _bar(p, (fx, fy), (fx, fy - roof_lo), 0.18 * M, shade(TIMBER, 0.85))
    roof = [at(0, 6), at(width, 6), at(width, 8), at(0, 8)]
    lo = [(px, py - roof_lo) for px, py in roof[:2]]
    hi = [(px, py - roof_hi) for px, py in roof[2:]]
    p.polygon([lo[0], lo[1], hi[0], hi[1]], MILL_SLATE, shade(MILL_SLATE, 0.6))
    for k in range(1, 3):
        f = k / 3
        _bar(
            p,
            (lo[0][0] + (hi[1][0] - lo[0][0]) * f, lo[0][1] + (hi[1][1] - lo[0][1]) * f),
            (lo[1][0] + (hi[0][0] - lo[1][0]) * f, lo[1][1] + (hi[0][1] - lo[1][1]) * f),
            0.06 * M,
            shade(MILL_SLATE, 0.8),
        )
    for k in range(pens):
        _fence(p, at(k * 6, 0), at(k * 6 + 6, 0), 1.3 * M)


def _meat_horse_head(p: Painter, x: float, y: float, coat: RGB) -> None:
    """A horse's head looking out over a stable half-door at (x, y), turned to the right: a long
    face with a white blaze, an ear up and its mane falling on the door."""
    p.polygon(
        [
            (x - 0.3 * M, y),
            (x - 0.2 * M, y - 0.9 * M),
            (x + 0.15 * M, y - 1.0 * M),
            (x + 0.6 * M, y - 0.55 * M),
            (x + 0.65 * M, y - 0.3 * M),
            (x + 0.2 * M, y - 0.2 * M),
            (x + 0.15 * M, y),
        ],
        coat,
    )
    _bar(p, (x + 0.1 * M, y - 0.9 * M), (x + 0.55 * M, y - 0.45 * M), 0.12 * M, (238, 232, 220))
    _bar(p, (x - 0.15 * M, y - 0.9 * M), (x - 0.1 * M, y - 1.25 * M), 0.12 * M, shade(coat, 0.7))
    _bar(p, (x - 0.3 * M, y - 0.85 * M), (x - 0.3 * M, y), 0.14 * M, (46, 36, 30))


def _meat_stables(p: Painter, u: float, v: float, long: float) -> None:
    """The stables of the delivery horses, a red-brick range 6 m across and `long` m back from
    (u, v), 4 m to its eaves: a row of stable doors in green on its shaded side, their top halves
    open with a horse looking out of some, small windows between and a slate roof with louvred
    vents along its ridge."""
    high = 4.0 * M
    top = p.hall(*MF.at(u, v), 6 * M, long * M, high, BRICK, None)
    left, front, right, back = top
    for a, b, tone in ((left, front, 1.0), (front, right, 0.78)):
        _bar(
            p, _on_wall(a, b, 0, 0.25 * M), _on_wall(a, b, 1, 0.25 * M), 0.3 * M, shade(STONE, tone)
        )
        _bar(
            p,
            _on_wall(a, b, 0, 3.8 * M),
            _on_wall(a, b, 1, 3.8 * M),
            0.35 * M,
            shade(DRESSING, tone),
        )
    doors = round(long / 3.2)
    coats = ((130, 78, 44), (70, 50, 40), (150, 120, 90))
    for k in range(doors):
        t = (k + 0.5) / doors
        half = 0.65 / long
        _patch(
            p,
            front,
            right,
            (t - half - 0.08 / long, t + half + 0.08 / long),
            (1.2 * M, high),
            shade(DRESSING, 0.8),
        )
        _patch(p, front, right, (t - half, t + half), (2.2 * M, high), shade(FOOD_GREEN, 0.8))
        _patch(p, front, right, (t - half, t + half), (1.3 * M, 2.2 * M), (34, 28, 26))
        if k % 2 == 0:
            hx, hy = _on_wall(front, right, t - half * 0.2, 2.2 * M)
            _meat_horse_head(p, hx, hy, coats[k // 2 % len(coats)])
        if k < doors - 1:
            w = (k + 1) / doors
            _patch(
                p,
                front,
                right,
                (w - 0.3 / long, w + 0.3 / long),
                (1.3 * M, 2.0 * M),
                shade(MILL_GLASS, 0.8),
            )
    _patch(p, left, front, (0.3, 0.7), (1.0 * M, high), (40, 34, 30))
    _gable_across(p, top, 2.0 * M, MILL_SLATE, BRICK)
    for t in (0.25, 0.75):
        nx, ny = _on_wall(left, back, t, 0)
        fx, fy = _on_wall(front, right, t, 0)
        cx, cy = (nx + fx) / 2, (ny + fy) / 2 - 2.0 * M
        p.hall(cx, cy + 0.3 * M, 1.0 * M, 1.0 * M, 0.7 * M, (176, 170, 160), MILL_SLATE)


def _meat_people(p: Painter, spots: list[tuple[float, float, str]]) -> None:
    """The meat works' people at (u, v): 'butcher' in a white smock, a blue apron and a straw
    boater, 'drover' in a brown coat and cap, 'clerk' in a dark coat and top hat."""
    layer = _mf_layer(p)
    for k, (u, v, kind) in enumerate(spots):
        facing = 1 if k % 2 else -1
        if kind == "butcher":
            _figure(
                layer,
                MF,
                u,
                v,
                MEAT_SMOCK,
                legs=(60, 58, 66),
                apron=MEAT_APRON,
                head="cap",
                hat=MEAT_BOATER,
                facing=facing,
            )
        elif kind == "drover":
            _figure(layer, MF, u, v, MEAT_DROVER, head="cap", hat=(54, 48, 40), facing=facing)
            x, y = MF.at(u, v)
            _bar(
                layer,
                (x + facing * 0.3 * M, y - 1.3 * M),
                (x + facing * 0.7 * M, y),
                0.06 * M,
                (90, 70, 50),
            )
        else:
            _figure(layer, MF, u, v, (40, 40, 48), head="top", facing=facing)
    p.image.alpha_composite(layer.image)


def _meat_chimney(p: Painter, u: float, v: float, tall: float) -> None:
    """The engine house's square chimney `tall` metres high on (u, v), dark red brick tapering
    from 2.8 m a side to 1.8 m over a stone-capped pedestal, with stone bands near its top, a
    corbelled crown and a dark mouth, coal smoke drifting from it."""
    base = p.hall(*MF.at(u, v), 3.8 * M, 3.8 * M, 3.6 * M, MEAT_STACK, shade(STONE, 1.05))
    _bar(
        p,
        _on_wall(base[0], base[1], 0, 0.25 * M),
        _on_wall(base[0], base[1], 1, 0.25 * M),
        0.5 * M,
        STONE,
    )
    _bar(
        p,
        _on_wall(base[1], base[2], 0, 0.25 * M),
        _on_wall(base[1], base[2], 1, 0.25 * M),
        0.5 * M,
        shade(STONE, 0.78),
    )

    def corner(s: float, w: float, z: float) -> Point:
        half = (1.4 - 0.5 * (z - 3.6) / (tall - 3.6)) if z >= 3.6 else 1.4
        return MF.at(u + s * half, v + w * half, z)

    z0, z1 = 3.6, tall
    for (s0, w0), (s1, w1), tone in (((-1, -1), (1, -1), 1.0), ((1, -1), (1, 1), 0.74)):
        p.polygon(
            [corner(s0, w0, z0), corner(s1, w1, z0), corner(s1, w1, z1), corner(s0, w0, z1)],
            shade(MEAT_STACK, tone),
        )
        for z in np.arange(z0 + 1.2, z1 - 3.0, 1.6):
            _bar(p, corner(s0, w0, z), corner(s1, w1, z), 0.05 * M, shade(MEAT_STACK, tone * 0.82))
        for z in (z1 - 2.6, z1 - 1.0):
            _bar(p, corner(s0, w0, z), corner(s1, w1, z), 0.35 * M, shade(STONE, tone))
    cap = [
        MF.at(u + s * 1.25, v + w * 1.25, z1 + 0.5) for s, w in ((-1, -1), (1, -1), (1, 1), (-1, 1))
    ]
    low = [MF.at(u + s * 1.25, v + w * 1.25, z1) for s, w in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    p.polygon([low[0], low[1], cap[1], cap[0]], shade(STONE, 0.95))
    p.polygon([low[1], low[2], cap[2], cap[1]], shade(STONE, 0.72))
    p.polygon(cap, shade(STONE, 1.1))
    mouth = [
        MF.at(u + s * 0.8, v + w * 0.8, z1 + 0.5) for s, w in ((-1, -1), (1, -1), (1, 1), (-1, 1))
    ]
    p.polygon(mouth, (36, 30, 30))
    sx, sy = MF.at(u, v, z1 + 1.2)
    p.soft(
        [
            (sx + (dx - r) * M, sy + (dy - 0.8 * r) * M, sx + (dx + r) * M, sy + (dy + 0.8 * r) * M)
            for dx, dy, r in ((0.4, -0.8, 0.8), (1.5, -2.2, 1.1), (3.0, -3.4, 1.4))
        ],
        (176, 174, 174),
        0.75,
        0.3,
    )


def _meat_engine_house(p: Painter, u: float, v: float) -> None:
    """The engine house that drives the ice machines, 9 by 7 m and 7 m to its eaves on (u, v):
    red brick with cream bands, tall round-headed windows lighting the engine inside and a slate
    roof with a louvred lantern."""
    high = 7 * M
    top = p.hall(*MF.at(u, v), 9 * M, 7 * M, high, BRICK, None)
    left, front, right, _ = top
    for a, b, tone in ((left, front, 1.0), (front, right, 0.78)):
        for drop in (0.4 * M, 3.0 * M):
            _bar(
                p, _on_wall(a, b, 0, drop), _on_wall(a, b, 1, drop), 0.3 * M, shade(DRESSING, tone)
            )
    for t in (0.2, 0.5, 0.8):
        p.polygon(_round_head(left, front, 9 * M, t, 1.3 * M, 0.9 * M, high - 0.5 * M), MILL_GLASS)
    for t in (0.3, 0.7):
        p.polygon(
            _round_head(front, right, 7 * M, t, 1.3 * M, 0.9 * M, high - 0.5 * M),
            shade(MILL_GLASS, 0.8),
        )
    p.gable(top, 2.6 * M, MILL_SLATE, BRICK)
    rb, rf = _ridge(top, 2.6 * M)
    lx, ly = _on_wall(rb, rf, 0.5, 0)
    lantern = p.hall(lx, ly + 0.3 * M, 3 * M, 1.2 * M, 1.0 * M, (176, 170, 160), None)
    for d in (0.35 * M, 0.7 * M):
        _bar(
            p,
            _on_wall(lantern[0], lantern[1], 0, d),
            _on_wall(lantern[0], lantern[1], 1, d),
            0.1 * M,
            (96, 92, 90),
        )
    p.gable(lantern, 0.6 * M, MILL_SLATE, (176, 170, 160))


def _meat_hides(p: Painter, u: float, v: float, layers: int) -> None:
    """A stack of salted hides 2.4 by 1.6 m on (u, v), folded flat `layers` deep, brown with salt
    crusting their edges."""
    for k in range(layers):
        top = p.hall(
            *MF.at(u, v, k * 0.18),
            2.4 * M,
            1.6 * M,
            0.18 * M,
            shade(MEAT_HIDE, 0.9 + 0.04 * (k % 2)),
            MEAT_HIDE,
        )
        left, front, right, back = top
        _bar(
            p,
            _on_wall(left, front, 0, 0.05 * M),
            _on_wall(left, front, 1, 0.05 * M),
            0.06 * M,
            MEAT_SALT,
        )
    cx, cy = _on_wall(_on_wall(left, back, 0.5, 0), _on_wall(front, right, 0.5, 0), 0.5, 0)
    p.blob(cx - 0.6 * M, cy - 0.25 * M, cx + 0.5 * M, cy + 0.2 * M, shade(MEAT_SALT, 0.92))


def _meat_casks(p: Painter, u: float, v: float, count: int) -> None:
    """A row of `count` tallow casks standing along the lit walls from (u, v), pale with tallow
    run down their staves and iron hoops."""
    for k in range(count):
        x, y = MF.at(u + k * 0.95, v)
        _meat_cask(p, x, y)


def _meat_cask(p: Painter, x: float, y: float) -> None:
    """One tallow cask 0.8 m across and 1 m high standing on (x, y)."""
    r, h = 0.4 * M, 1.0 * M
    p.polygon(
        [
            (x - r, y),
            (x - r * 1.08, y - h / 2),
            (x - r, y - h),
            (x + r, y - h),
            (x + r * 1.08, y - h / 2),
            (x + r, y),
        ],
        (150, 110, 72),
    )
    p.polygon(
        [
            (x + r * 0.2, y),
            (x + r * 0.3, y - h / 2),
            (x + r * 0.2, y - h),
            (x + r, y - h),
            (x + r * 1.08, y - h / 2),
            (x + r, y),
        ],
        (118, 86, 58),
    )
    for z in (0.15, 0.85):
        _bar(p, (x - r * 1.04, y - z * h), (x + r * 1.04, y - z * h), 0.07 * M, (60, 56, 56))
    p.ellipse(x - r, y - h - r / 2, x + r, y - h + r / 2, MEAT_TALLOW)


def _meat_store(p: Painter, u: float, v: float, long: float, deep: float) -> None:
    """The hide and tallow store, `long` by `deep` m and 4.2 m to its eaves on (u, v): red brick
    with a stone band, two wide plank doors standing open on its lit side and a slate roof."""
    high = 4.2 * M
    top = p.hall(*MF.at(u, v), long * M, deep * M, high, BRICK, None)
    left, front, right, _ = top
    for a, b, tone in ((left, front, 1.0), (front, right, 0.78)):
        _bar(
            p, _on_wall(a, b, 0, 0.3 * M), _on_wall(a, b, 1, 0.3 * M), 0.25 * M, shade(STONE, tone)
        )
        _bar(
            p,
            _on_wall(a, b, 0, 4.0 * M),
            _on_wall(a, b, 1, 4.0 * M),
            0.4 * M,
            shade(BRICK, 0.8 * tone),
        )
    for t in (0.28, 0.72):
        _patch(p, left, front, (t - 1.2 / long, t + 1.2 / long), (1.2 * M, high), (46, 36, 32))
        _patch(
            p, left, front, (t - 2.0 / long, t - 1.2 / long), (1.2 * M, high), shade(TIMBER, 0.9)
        )
    _patch(p, front, right, (0.4, 0.6), (1.0 * M, 2.2 * M), shade(MILL_GLASS, 0.8))
    p.gable(top, 2.0 * M, MILL_SLATE, BRICK)


def mega_meat_factory() -> Sprite:
    """A meat-packing quarter filling its cell: on the left the company's three-storey office of
    red brick, its pediment bearing the gilt ox head, before long lairs of pens full of brown
    steers under a lair roof where drovers bring the cattle in; behind them the long red-brick
    slaughter hall with tidy rows of round-headed windows and a louvred ridge vent, the butcher's
    sign of the white ox head hung at its corner, the engine house that drives the ice machines
    and its tall square chimney; on the right the tall white-tiled cold store of five floors with
    refrigerating plants on its roof beside a lower one, a loading dock along them where butchers
    in white smocks load refrigerator vans on the siding, and in front the hide and tallow store
    with salted hides and casks stacked by its doors and meat wagons drawn up in the yard."""
    p = Painter(70, 72, (35, 52))
    _mf_lay(
        p,
        [(-14, -2.5), (-14, 6.5), (27, 6.5), (27, -14), (24, -25), (4, -25), (4, -2.5)],
        "setts",
        51,
    )
    _mf_lay(p, [(-15, 5), (6, 5), (6, 9), (-15, 9)], "setts", 52, fray=0.5)
    _mf_lay(p, [(-31, -15), (-15, -15), (-15, 1), (-31, 1)], "flagstones", 53)
    _mf_lay(p, [(-26, 3), (-14, 3), (-14, 18), (-26, 18)], "cinders", 54, fray=0.6)
    _mf_lay(p, [(-10, -30), (-5, -30), (-4, -12), (-9, -12)], "earth", 56, fray=0.7)
    _meat_chimney(p, -22.5, 15.0, 26)
    _meat_engine_house(p, -20.5, 8.0)
    hall = _meat_hall(p, *MF.at(-4.0, 14.5), (22 * M, 10 * M, 10 * M), (1, 4))
    _butcher_sign(p, *_on_wall(hall[0], hall[1], 0.02, 1.6 * M))
    _meat_cold_store(p, *MF.at(13.5, 11.0), (11 * M, 12 * M, 18 * M), 2)
    _meat_dock(p, *MF.at(10.25, 3.8), 18.5)
    _meat_cold_store(p, *MF.at(22.5, 8.5), (6 * M, 10 * M, 7 * M), 1)
    _meat_office(p, *MF.at(-21.5, -5.5), 14 * M, 10 * M)
    _works_siding(p, MF.at(-14, 0.0), MF.at(26, 0.0))
    for u in (-9.5, -2.5):
        _meat_cattle_wagon(p, *MF.at(u, 0.0))
    for u in (7.0, 15.0, 23.5):
        _meat_van(p, *MF.at(u, 0.0))
    _meat_people(
        p,
        [
            (-16.0, -12.5, "clerk"),
            (6.0, -3.5, "butcher"),
            (11.5, -3.0, "butcher"),
            (18.5, -3.0, "butcher"),
        ],
    )
    _meat_lairage(p, -13.0, -12.5, 3, (2, 3, 2))
    _mf_meat_wagon(p, 8.5, -6.0)
    _mf_meat_wagon(p, 13.5, -8.0)
    _meat_people(p, [(17.0, -6.5, "drover")])
    _meat_store(p, 9.5, -17.0, 10, 7)
    _meat_stables(p, 22.0, -12.5, 13)
    _meat_hides(p, 7.0, -23.0, 5)
    _meat_hides(p, 10.0, -23.6, 3)
    for u, v in ((-7.5, -16.5), (-6.0, -20.0), (-8.0, -23.5)):
        _meat_steer(p, *MF.at(u, v), -1)
    _meat_casks(p, 13.0, -22.5, 3)
    _meat_casks(p, 13.5, -23.8, 2)
    _meat_people(
        p,
        [
            (-4.0, -18.0, "drover"),
            (-9.5, -26.5, "drover"),
            (8.5, -20.5, "butcher"),
            (17.0, -21.0, "drover"),
        ],
    )
    return p.sprite()


# The smoked-meats works: its sausage kitchen's clean red brick, the steam of its coppers, the chips
# of its wood yard and the pork butchers in white with red aprons.
SAUS_BRICK: RGB = (172, 100, 76)
SAUS_APRON: RGB = (176, 64, 62)
SAUS_STEAM: RGB = (240, 240, 242)
SAUS_CHIPS: RGB = (214, 186, 140)


def _saus_people(p: Painter, spots: list[tuple[float, float, str]]) -> None:
    """The works' people at (u, v): 'butcher' a pork butcher in a white smock, red apron and
    white cap, 'carter' in a brown coat and cap, 'wife' a customer in a long dark dress and
    bonnet."""
    layer = _mf_layer(p)
    for k, (u, v, kind) in enumerate(spots):
        facing = 1 if k % 2 else -1
        if kind == "butcher":
            _figure(
                layer,
                MF,
                u,
                v,
                MEAT_SMOCK,
                legs=(60, 58, 66),
                apron=SAUS_APRON,
                head="cap",
                hat=MEAT_SMOCK,
                facing=facing,
            )
        elif kind == "carter":
            _figure(layer, MF, u, v, (96, 80, 62), head="cap", hat=(58, 50, 42), facing=facing)
        else:
            _figure(
                layer,
                MF,
                u,
                v,
                (70, 50, 70),
                skirt=True,
                head="bonnet",
                hat=(60, 44, 60),
                basket=True,
                facing=facing,
                tall=1.6,
            )
    p.image.alpha_composite(layer.image)


def _saus_kitchen(p: Painter, u: float, v: float, long: float, deep: float) -> None:
    """The sausage kitchen where the meat is chopped, filled into skins and boiled, `long` along
    the lit walls and `deep` back from (u, v), 7.5 m to its eaves: clean red brick on a stone
    plinth with cream bands, white-tiled loading doors, two floors of tall windows, and a slate
    roof with three louvred vents over its boiling coppers, steam drifting from them."""
    high = 7.5 * M
    top = p.hall(*MF.at(u, v), long * M, deep * M, high, SAUS_BRICK, None)
    left, front, right, _ = top
    for a, b, tone in ((left, front, 1.0), (front, right, 0.78)):
        _bar(
            p, _on_wall(a, b, 0, 0.3 * M), _on_wall(a, b, 1, 0.3 * M), 0.6 * M, shade(COPING, tone)
        )
        for drop in (3.6 * M, 7.2 * M):
            _bar(
                p,
                _on_wall(a, b, 0, drop),
                _on_wall(a, b, 1, drop),
                0.3 * M,
                shade(COPING, tone * 0.95),
            )
    count = round(long / 2.6)
    doors = (1, count - 2)
    for k in range(count):
        t = (k + 0.5) / count
        _craft_casement(p, left, front, long * M, t, 1.1 * M, (0.9 * M, 2.9 * M), WINDOW)
        if k in doors:
            _patch(p, left, front, (t - 1.3 / long, t + 1.3 / long), (3.9 * M, high), MEAT_SMOCK)
            _patch(p, left, front, (t - 1.0 / long, t + 1.0 / long), (4.2 * M, high), (52, 44, 42))
        else:
            _craft_casement(p, left, front, long * M, t, 1.1 * M, (4.4 * M, 6.6 * M), WINDOW)
    for k in range(round(deep / 3)):
        t = (k + 0.5) / round(deep / 3)
        for head, foot in ((0.9, 2.9), (4.4, 6.6)):
            _craft_casement(
                p, front, right, deep * M, t, 1.1 * M, (head * M, foot * M), shade(WINDOW, 0.8)
            )
    rise = deep * 0.38 * M
    p.gable(top, rise, MILL_SLATE, SAUS_BRICK)
    rb, rf = _ridge(top, rise)
    for k, t in enumerate((0.2, 0.5, 0.8)):
        cx, cy = _on_wall(rb, rf, t, 0)
        vent = p.hall(cx, cy + 0.3 * M, 1.6 * M, 1.6 * M, 1.1 * M, (170, 164, 156), None)
        for d in (0.35 * M, 0.75 * M):
            _bar(
                p,
                _on_wall(vent[0], vent[1], 0.1, d),
                _on_wall(vent[0], vent[1], 0.9, d),
                0.12 * M,
                (80, 74, 72),
            )
        p.gable(vent, 0.5 * M, MILL_SLATE, (170, 164, 156))
        sx, sy = vent[1][0], vent[1][1] - 1.2 * M
        p.soft(
            [
                (sx + dx * M - r * M, sy - dy * M - r * M, sx + dx * M + r * M, sy - dy * M + r * M)
                for dx, dy, r in ((0.3, 0.4, 0.6), (0.9, 1.4, 0.8), (1.6, 2.4, 0.9))
            ],
            SAUS_STEAM,
            0.7 if k != 1 else 0.55,
            0.3,
        )


def _saus_rack(p: Painter, u: float, v: float) -> None:
    """A smoke trolley on (u, v): an iron frame 1.6 m long on four small wheels, its rods hung
    with loops of sausage ready for the smokehouse."""
    frame = (60, 56, 56)
    for du, dv in ((0, 0), (1.6, 0), (0, 0.8), (1.6, 0.8)):
        _bar(p, MF.at(u + du, v + dv, 0.2), MF.at(u + du, v + dv, 1.9), 0.08 * M, frame)
        x, y = MF.at(u + du, v + dv, 0.12)
        p.ellipse(x - 0.14 * M, y - 0.14 * M, x + 0.14 * M, y + 0.14 * M, (40, 38, 38))
    for k, dv in enumerate((0.7, 0.45, 0.2)):
        _bar(p, MF.at(u - 0.1, v + dv, 1.85), MF.at(u + 1.7, v + dv, 1.85), 0.06 * M, frame)
        for s in np.arange(0.1, 1.6, 0.2):
            x, y = MF.at(u + s, v + dv, 1.82)
            low = y + (0.7 + 0.12 * ((round(s * 10) + k) % 2)) * M
            colour = SAUSAGE if (round(s * 5) + k) % 3 else shade(HAM, 1.1)
            _bar(p, (x, y), (x - 0.05 * M, low), 0.14 * M, shade(colour, 0.85 + 0.05 * k))
    for du in (0, 1.6):
        _bar(p, MF.at(u + du, v, 1.9), MF.at(u + du, v + 0.8, 1.9), 0.08 * M, frame)


def _saus_wood_yard(p: Painter, u0: float, v0: float, piles: int, long: float) -> None:
    """The wood yard of the smokehouses from (u0, v0): `piles` long piles of split beech and oak
    `long` m along the lit walls one behind the other, stacked between stakes, and at their left
    end a chopping block with an axe standing in it among a scatter of pale chips."""
    cx, cy = MF.at(u0 - 1.6, v0 + 1.0)
    p.soft([(cx - 1.1 * M, cy - 0.5 * M, cx + 1.1 * M, cy + 0.5 * M)], SAUS_CHIPS, 0.55, 0.2)
    block = p.hall(cx, cy, 0.7 * M, 0.7 * M, 0.6 * M, (120, 90, 64), SAUS_CHIPS)
    hx, hy = _on_wall(block[0], block[2], 0.5, 0)
    _bar(p, (hx, hy), (hx + 0.35 * M, hy - 0.7 * M), 0.08 * M, (150, 112, 76))
    _bar(p, (hx - 0.12 * M, hy - 0.05 * M), (hx + 0.12 * M, hy + 0.06 * M), 0.18 * M, (90, 92, 98))
    for k in range(piles - 1, -1, -1):
        x, y = MF.at(u0 + long / 2, v0 + k * 1.8)
        _craft_log_pile(p, x, y, long * M, (1.9 - 0.15 * k) * M)
        for s in (0.1, long - 0.1):
            _bar(
                p,
                MF.at(u0 + s, v0 + k * 1.8 - 0.5),
                MF.at(u0 + s, v0 + k * 1.8 - 0.5, 2.1 - 0.15 * k),
                0.12 * M,
                shade(TIMBER, 0.6),
            )


def _saus_pigs(p: Painter, u0: float, v0: float, long: float, deep: float) -> None:
    """A pen of churned mud `long` by `deep` m from (u0, v0) fenced with rails, two whitewashed
    sties at its back and pink pigs rooting in it, drawn twice their size (BEAST)."""
    near_left, near_right = MF.at(u0, v0), MF.at(u0 + long, v0)
    far_left, far_right = MF.at(u0, v0 + deep), MF.at(u0 + long, v0 + deep)
    grounds.lay(p, [near_left, near_right, far_right, far_left], "mud", fray=0.4, seed=61)
    _fence(p, near_left, far_left, M)
    _fence(p, far_left, far_right, M)
    _craft_sty(p, *MF.at(u0 + long - 2.2, v0 + deep - 1.8))
    _craft_sty(p, *MF.at(u0 + 2.2, v0 + deep - 1.8))
    trough = p.hall(
        *MF.at(u0 + long * 0.5, v0 + deep - 1.2),
        2.2 * M,
        0.6 * M,
        0.5 * M,
        shade(TIMBER, 0.8),
        (120, 96, 70),
    )
    _bar(
        p,
        _on_wall(trough[3], trough[2], 0.2, 0),
        _on_wall(trough[3], trough[2], 0.7, 0),
        0.08 * M,
        (150, 130, 90),
    )
    spots = ((0.55, 0.55, 1), (0.2, 0.34, -1), (0.78, 0.3, -1), (0.4, 0.14, 1), (0.66, 0.08, 1))
    for fu, fv, facing in spots:
        _pig(p, *MF.at(u0 + long * fu, v0 + deep * fv), BEAST, facing)
    _fence(p, near_left, near_right, M)
    _fence(p, near_right, far_right, M)


def _saus_boiler(p: Painter, u: float, v: float) -> None:
    """The boiler house leaning on the sausage kitchen's end, 4 by 6 m and 3.4 m to its eaves on
    (u, v): red brick with a cream band, a coal door, a lean-to slate roof rising to end against
    the kitchen's wall under its upper windows, and a tall iron stovepipe smoking above it."""
    high = 3.4 * M
    top = p.hall(*MF.at(u, v), 4 * M, 6 * M, high, shade(SAUS_BRICK, 0.92), None)
    left, front, right, back = top
    for a, b, tone in ((left, front, 1.0), (front, right, 0.78)):
        _bar(
            p, _on_wall(a, b, 0, 3.1 * M), _on_wall(a, b, 1, 3.1 * M), 0.3 * M, shade(COPING, tone)
        )
    _patch(p, front, right, (0.35, 0.65), (1.4 * M, high), (40, 34, 32))
    rise = 0.9 * M
    high_left, high_back = (left[0], left[1] - rise), (back[0], back[1] - rise)
    p.polygon([left, high_left, front], shade(SAUS_BRICK, 0.92))
    p.polygon([high_left, front, right, high_back], MILL_SLATE, shade(MILL_SLATE, 0.6))
    for t in (0.25, 0.5, 0.75):
        _bar(
            p,
            _on_wall(high_left, front, t, 0),
            _on_wall(high_back, right, t, 0),
            0.06 * M,
            shade(MILL_SLATE, 0.8),
        )
    px, py = _on_wall(
        _on_wall(high_left, high_back, 0.5, 0), _on_wall(front, right, 0.5, 0), 0.3, 0
    )
    _bar(p, (px, py), (px, py - 6.0 * M), 0.35 * M, (52, 50, 52))
    _bar(p, (px - 0.25 * M, py - 6.0 * M), (px + 0.25 * M, py - 6.0 * M), 0.2 * M, (40, 38, 40))
    p.soft(
        [
            (
                px + dx * M - r * M,
                py - (6.6 + dy) * M - r * M,
                px + dx * M + r * M,
                py - (6.6 + dy) * M + r * M,
            )
            for dx, dy, r in ((0.3, 0.2, 0.5), (1.0, 1.2, 0.8), (2.0, 2.2, 1.0))
        ],
        (180, 178, 178),
        0.6,
        0.3,
    )


def _saus_barrow(p: Painter, u: float, v: float) -> None:
    """The butcher's boy's delivery barrow on (u, v): a box on two tall wheels, painted red and
    lettered in white, its lid propped open over a white cloth and coils of sausage, its handles
    resting on a stand."""
    box = p.hall(*MF.at(u, v, 0.7), 1.4 * M, 0.9 * M, 0.7 * M, SAUS_APRON, MEAT_SMOCK)
    left, front, right, back = box
    _bar(
        p,
        _on_wall(left, front, 0.15, 0.35 * M),
        _on_wall(left, front, 0.85, 0.35 * M),
        0.12 * M,
        MEAT_SMOCK,
    )
    cx, cy = _on_wall(_on_wall(left, back, 0.5, 0), _on_wall(front, right, 0.5, 0), 0.5, 0)
    p.blob(cx - 0.4 * M, cy - 0.2 * M, cx + 0.4 * M, cy + 0.15 * M, SAUSAGE)
    p.polygon(
        [left, back, (back[0], back[1] - 0.7 * M), (left[0], left[1] - 0.7 * M)],
        shade(SAUS_APRON, 0.8),
    )
    for dv in (-0.15, 1.05):
        x, y = MF.at(u + 0.2, v + dv - 0.45, 0.55)
        p.ellipse(x - 0.55 * M, y - 0.55 * M, x + 0.55 * M, y + 0.55 * M, (50, 44, 40))
        p.ellipse(x - 0.42 * M, y - 0.42 * M, x + 0.42 * M, y + 0.42 * M, SAUS_APRON)
        p.blob(x - 0.1 * M, y - 0.1 * M, x + 0.1 * M, y + 0.1 * M, (50, 44, 40))
    for dv in (-0.3, 0.3):
        _bar(
            p,
            MF.at(u - 0.7, v + dv, 0.75),
            MF.at(u - 1.6, v + dv, 0.6),
            0.08 * M,
            shade(TIMBER, 0.7),
        )
        _bar(
            p, MF.at(u - 1.4, v + dv, 0.62), MF.at(u - 1.4, v + dv, 0), 0.07 * M, shade(TIMBER, 0.6)
        )


def mega_sausage_maker() -> Sprite:
    """A great smoked-meats works filling its cell: on the street a grand pork butcher's house of
    three half-timbered storeys over its shop, its windows of sausages and hams under red and
    pink awnings and the gilt pig hung at its corner; behind the yard a long curing hall of
    smoke-browned brick fronted by three tall smokehouses, wood smoke rising from their lanterns
    and beech logs stacked by them, and beside it the sausage kitchen of clean red brick steaming
    from the vents over its coppers. An inner yard wall with the gilt pig standing on the iron
    arch of its gateway closes the delivery yard, where meat wagons are loaded and butchers wheel
    trolleys of sausage to the smokehouses; before it pink pigs root in pens by their sties and
    the year's beech and oak lies stacked in an open wood store."""
    p = Painter(70, 72, (35, 52))

    def logs(on_bed: Callable[[float, float], Point]) -> None:
        for z, ws in ((0.2, (-0.55, 0.0, 0.55)), (0.62, (-0.28, 0.28))):
            for w in ws:
                a, b = on_bed(-1.5, w), on_bed(1.5, w)
                _bar(p, (a[0], a[1] - z * M), (b[0], b[1] - z * M), 0.5 * M, (96, 72, 54))
                p.ellipse(
                    b[0] - 0.24 * M,
                    b[1] - z * M - 0.24 * M,
                    b[0] + 0.24 * M,
                    b[1] - z * M + 0.24 * M,
                    (214, 184, 136),
                )

    _mf_lay(p, [(-29, -19), (-6, -19), (-6, -3), (-29, -3)], "setts", 62, fray=0.5)
    _mf_lay(p, [(-7, -14.5), (26, -14.5), (26, -1), (-7, -1)], "earth", 63)
    _mf_lay(p, [(-18, 0), (8, 0), (8, 8.5), (-18, 8.5)], "setts", 64, fray=0.6)
    _mf_lay(p, [(1, -29), (7, -29), (7, -14.5), (1, -14.5)], "earth", 65, fray=0.7)
    _mf_lay(p, [(8, -27), (24, -27), (24, -16), (8, -16)], "earth", 66, fray=0.8)
    _craft_curing_hall(p, *MF.at(-5.0, 14.0), 30 * M, 9 * M, 8 * M)
    for u in (-13.0, -6.5, 0.0):
        _craft_smokehouse(p, *MF.at(u, 5.5), 10)
    for u in (-9.8, -3.3):
        _craft_log_pile(p, *MF.at(u, 4.5), 2.0 * M, 1.4 * M)
    _saus_kitchen(p, 17.0, 2.5, 16, 10)
    _saus_boiler(p, 27.0, 0.5)
    _saus_people(p, [(-14.5, 1.5, "butcher"), (5.5, -1.5, "butcher")])
    _saus_rack(p, -10.0, 1.0)
    _saus_rack(p, 3.0, -3.0)
    house = _craft_butcher_house(p, *MF.at(-15.0, -10.5), 16 * M, 9 * M, 3)
    _craft_pig_sign(p, *_on_wall(house[0], house[1], 0.02, 1.0 * M))
    _lamp_post(p, *MF.at(-8.0, -17.5), 4)
    _saus_barrow(p, -17.0, -18.0)
    _mf_meat_wagon(p, 10.5, -7.0)
    _mf_meat_wagon(p, 17.0, -10.0)
    _saus_people(p, [(-1.0, -9.0, "butcher"), (14.0, -5.5, "carter"), (22.5, -8.0, "butcher")])
    _craft_street_wall(p, MF.at(-7.0, -14.5), MF.at(1.5, -14.5))
    _craft_street_wall(p, MF.at(6.5, -14.5), MF.at(24.5, -14.5))
    _craft_pig_gate(p, *MF.at(4.0, -14.5), 5, 3.0)
    _food_cart(p, *MF.at(17.5, -17.2), 3.4, 0.4, FOOD_SETTS, logs)
    _saus_pigs(p, -8.0, -26.5, 12.0, 8.5)
    _saus_wood_yard(p, 9.5, -23.0, 3, 10.0)
    _saus_people(
        p,
        [
            (-13.0, -21.0, "wife"),
            (-11.0, -20.0, "wife"),
            (-18.5, -19.5, "butcher"),
            (4.5, -18.0, "carter"),
            (21.5, -21.0, "carter"),
        ],
    )
    return p.sprite()
