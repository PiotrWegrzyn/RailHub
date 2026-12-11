"""The carriages from 1931 on (railroads.ui.pixel.wagon_eras): smooth steel coaches in crimson and
cream, from 1955 fluted ones of stainless steel with a blue band of wide windows, and from 1972
white ones with a ribbon of dark glass over a red line; the mail's in its purple with an envelope
on it, an express's dining car, and the sections a maglev runs with.

Sizes are in model cells, as in railroads.ui.pixel.trains: u along the track, v across it, z up
from the rails.
"""

from railroads.sim.goods import Good
from railroads.ui.pixel.classic_carriages import arched_roof, bellows
from railroads.ui.pixel.early_carriages import CREAM, GLASS, LIT, PURPLE
from railroads.ui.pixel.models import RGB, Model, Vec3, keeping_fine, shade
from railroads.ui.pixel.steel_parts import ALONG, HAIR, UP, WHEEL_STEEL
from railroads.ui.pixel.wagon_bodies import (
    BRASS,
    BRIGHT_IRON,
    INSIDE,
    IRONWORK,
    STEEL_FRAME,
    Patch,
    frame_on_bogies,
    glazed,
    lengths,
    painted,
)
from railroads.ui.pixel.wagon_eras import Era
from railroads.ui.pixel.wagon_letters import lettering
from railroads.ui.pixel.wagon_people import diners, passengers
from railroads.ui.pixel.wagon_shapes import add, block, flat, on_end, on_side, roll, turned

GILT: RGB = (238, 196, 96)
STAINLESS: RGB = (206, 210, 216)
UMBER: RGB = (136, 82, 54)
WHITE: RGB = (238, 240, 242)


def steel_carriage(m: Model, good: Good, full: bool, e: Era) -> None:
    """A carriage from 1931 on for passengers or mail."""
    if good == Good.MAIL:
        _mail(m, full, e)
    else:
        COACHES[e.generation](m, full, e)


def _run(m: Model, e: Era, h: float) -> None:
    """Two bogies under a long steel frame, and between them the boxes under its floor: batteries,
    air tanks and from 1955 what cools it."""
    frame_on_bogies(
        m, e, h, STEEL_FRAME, WHEEL_STEEL, (196, 164, 70) if e.generation == 7 else None
    )
    if not keeping_fine():
        return
    top, reach = e.floor - 0.02, h - 0.215
    boxes: tuple[tuple[float, float, float, RGB], ...] = (
        (-1.0, -0.62, 0.03, (96, 96, 100)), (-0.54, -0.36, 0.022, (70, 72, 76)), (-0.26, 0.12, 0.034, (84, 86, 92)),
        (0.2, 0.42, 0.024, (110, 108, 104)), (0.5, 1.0, 0.03, (80, 82, 86)),
    )  # fmt: skip
    for a, b, deep, color in boxes:
        for side in (1.0, -1.0):
            low, high = sorted((side * 0.016, side * (e.wide - 0.016)))
            u0, u1 = a * reach, b * reach
            block(m, (u0, u1), (low, high), (top - deep, top), color, shade(color, 1.2))
            for k in range(1, max(2, round((u1 - u0) / 0.024))):
                u = u0 + (u1 - u0) * k / max(2, round((u1 - u0) / 0.024))
                on_side(
                    m,
                    (u, u + HAIR),
                    (top - deep + UP, top - UP),
                    side * (e.wide - 0.0155),
                    side,
                    shade(color, 0.6),
                )


def _far(
    m: Model,
    h: float,
    wide: float,
    bands: list[tuple[float, float, RGB]],
    roof: tuple[float, float, RGB],
) -> None:
    """A coach far out: its side as bands of colour one over another, and its roof."""
    with m.coarse():
        for low, high, color in bands:
            m.box((-h, h), (-wide, wide), (low, high), color)
        m.box((-h, h), (-wide - 0.003, wide + 0.003), (roof[0], roof[1]), roof[2])


def _ends(
    m: Model,
    body: float,
    wide: float,
    z: tuple[float, float],
    bands: list[tuple[float, float, RGB]],
) -> None:
    """A coach's two ends, in its sides' bands, with a lamp over each buffer."""
    z0, z1 = z
    for out in (1.0, -1.0):
        end = out * body
        on_end(m, end, (-wide, wide), z, out, bands[0][2])
        for k, (low, high, color) in enumerate(bands):
            on_end(
                m,
                end + out * (0.0003 + 0.0002 * k),
                (-wide, wide),
                (max(z0, low), min(z1, high)),
                out,
                shade(color, 0.96),
            )
        for v in (-wide, wide - 0.004):
            on_end(m, end + out * 0.0018, (v, v + 0.004), z, out, shade(bands[0][2], 0.7))
        for v in (-wide + 0.016, wide - 0.024):
            on_end(
                m, end + out * 0.002, (v, v + 0.008), (z0 + 0.012, z0 + 0.019), out, (206, 52, 44)
            )


def _roof_vents(m: Model, spots: list[float], high: float, color: RGB) -> None:
    for u in spots:
        turned(m, (u, 0.0, high - 0.003), ((0.0095, 0.0), (0.0095, 0.006), (0.0062, 0.0095)), (shade(color, 0.8), shade(color, 1.1)),
               sides=8, top=shade(color, 1.26))  # fmt: skip


def _door(
    m: Model,
    at: float,
    z: tuple[float, float],
    light: tuple[float, float],
    wide: float,
    paint: RGB,
    glass: RGB,
    lift: float = 0.0012,
) -> None:
    """A coach's door: its leaf in a dark joint, a window, and a handle."""
    z0, z1 = z
    half = 0.0205
    painted(
        m,
        [
            (at - half, at + half, z0, z1, shade(paint, 0.45)),
            (at - half + ALONG, at + half - ALONG, z0 + UP * 0.6, z1 - UP * 0.6, paint),
        ],
        wide,
        lift,
    )
    glazed(m, at, 0.0088, light, wide, shade(paint, 1.3), glass, lift + 0.0006)
    painted(
        m,
        [(at + 0.0112, at + 0.0112 + HAIR, light[0] - 0.026, light[0] - 0.014, BRIGHT_IRON)],
        wide,
        lift + 0.0012,
    )


def _steps(m: Model, at: float, e: Era) -> None:
    for out in (1.0, -1.0):
        for low, reach in ((e.floor - 0.014, 0.0), (e.floor - 0.032, 0.0015)):
            v = tuple(sorted((out * (e.wide - 0.014), out * (e.wide + reach))))
            block(m, (at - 0.018, at + 0.018), v, (low, low + 0.0032), IRONWORK, BRIGHT_IRON)


# 1931 to 1954 ----------------------------------------------------------------------------------


def _crimson(m: Model, full: bool, e: Era) -> None:
    """A steel coach in crimson with a cream band round its windows, lined in black and gold: wide
    windows with sliding lights at their tops, a door at each end, and shell vents on the roof."""
    crimson, cream = (164, 38, 46), (240, 224, 184)
    h, wide = e.coach_half, e.wide
    _run(m, e, h)
    z0, top, crown = e.floor - 0.004, e.top, e.top + 0.027
    body = h - 0.006
    low, high = z0 + 0.062, top - 0.014
    roof = (112, 110, 114)
    glass = LIT if full else GLASS
    bands = [(z0, low, crimson), (low, high, cream), (high, top, crimson)]
    _far(
        m,
        body,
        wide,
        [
            (z0, low, crimson),
            (low, low + 0.012, cream),
            (low + 0.012, high - 0.01, glass),
            (high - 0.01, high, cream),
            (high, top, crimson),
        ],
        (top, crown, roof),
    )
    if not keeping_fine():
        return
    end = 0.05
    light = (low + 0.0125, high - 0.0135)
    seats = []
    bays = [
        (-body, -body + end),
        *lengths(-body + end, body - end, 2 * (body - end) / 8 + 1e-6),
        (body - end, body),
    ]
    for k, (a, b) in enumerate(bays):
        c, half = (a + b) / 2, (b - a) / 2
        for out in (1.0, -1.0):
            on_side(m, (a, b), (z0, top), out * wide, out, crimson)
        patches: list[Patch] = [
            (a, b, z0, z0 + UP, shade(crimson, 0.6)), (a, b, low, high, cream), (a, b, low - UP, low - UP + HAIR, GILT),
            (a, b, low, low + HAIR, (60, 40, 40)), (a, b, high, high + HAIR, (60, 40, 40)),
        ]  # fmt: skip
        painted(m, patches, wide)
        if k in (0, len(bays) - 1):
            _door(m, c, (z0 + UP, high + UP), (light[0], light[1]), wide, crimson, glass)
            _steps(m, c, e)
            continue
        width = half - 0.0135
        glazed(m, c, width, light, wide, (92, 52, 46), glass, 0.0024)
        vent = light[1] - UP * 1.5
        painted(
            m,
            [
                (c - width, c + width, vent, vent + HAIR, (206, 200, 186)),
                (c, c + HAIR, vent, light[1], (206, 200, 186)),
            ],
            wide,
            0.0036,
        )
        seats += [((c - width, c - 0.001), light), ((c + 0.001, c + width), light)]
        if k in (2, len(bays) - 3):
            lettering(m, "1" if k == 2 else "2", (c, (z0 + low) / 2), wide + 0.002, GILT)
    if full:
        passengers(m, seats, wide + 0.0024)
    number = bays[len(bays) // 2]
    for out in (1.0, -1.0):
        lettering(
            m,
            "24718",
            (out * (number[0] + number[1]) / 2, (z0 + low) / 2),
            wide + 0.002,
            GILT,
            block=True,
            only=out,
        )
    _ends(m, body, wide, (z0, top), bands)
    bellows(m, body, (z0 + 0.004, top + 0.004))
    arched_roof(m, body, wide - 0.001, (top, crown), roof, 0.12)
    _roof_vents(m, [body * s for s in (-0.8, -0.48, -0.16, 0.16, 0.48, 0.8)], crown, roof)


# 1955 to 1971 ----------------------------------------------------------------------------------


def _fluted(
    span: tuple[float, float], z: tuple[float, float], color: RGB = STAINLESS
) -> list[Patch]:
    """Fluted stainless steel: bright and dark lines by turns along a side."""
    (a, b), (z0, z1) = span, z
    count = int((z1 - z0) / UP / 2)
    step = (z1 - z0) / max(1, count)
    return [
        (a, b, z0 + step * k, z0 + step * k + HAIR, shade(color, 0.62)) for k in range(1, count)
    ]


def _silver(m: Model, full: bool, e: Era) -> None:
    """A coach of stainless steel, fluted under and over a blue band of wide windows, its doors
    folded into its ends, and cooling units in a fairing along its roof."""
    blue = (44, 78, 138)
    h, wide = e.coach_half, e.wide
    _run(m, e, h)
    z0, top, crown = e.floor - 0.006, e.top, e.top + 0.025
    body = h - 0.006
    low, high = z0 + 0.064, top - 0.02
    roof = (150, 154, 160)
    glass = LIT if full else (70, 88, 112)
    bands = [(z0, low, STAINLESS), (low, high, blue), (high, top, STAINLESS)]
    _far(
        m,
        body,
        wide,
        [
            (z0, low, STAINLESS),
            (low, low + 0.01, blue),
            (low + 0.01, high - 0.008, shade(glass, 0.9)),
            (high - 0.008, high, blue),
            (high, top, STAINLESS),
        ],
        (top, crown, roof),
    )
    if not keeping_fine():
        return
    end = 0.052
    light = (low + 0.0105, high - 0.0085)
    seats = []
    bays = [
        (-body, -body + end),
        *lengths(-body + end, body - end, 2 * (body - end) / 8 + 1e-6),
        (body - end, body),
    ]
    for k, (a, b) in enumerate(bays):
        c, half = (a + b) / 2, (b - a) / 2
        for out in (1.0, -1.0):
            on_side(m, (a, b), (z0, top), out * wide, out, STAINLESS)
        painted(
            m,
            [*_fluted((a, b), (z0 + UP, low - UP)), *_fluted((a, b), (high + UP * 0.5, top)), (a, b, z0, z0 + HAIR, shade(STAINLESS, 0.6)),
             (a, b, low, high, blue), (a, b, low, low + HAIR, (236, 240, 246)), (a, b, high - UP, high - UP + HAIR, (236, 240, 246))],
            wide,
        )  # fmt: skip
        if k in (0, len(bays) - 1):
            _door(m, c, (z0 + UP, high + UP), light, wide, shade(STAINLESS, 0.94), glass)
            _steps(m, c, e)
            continue
        width = half - 0.0085
        glazed(m, c, width, light, wide, shade(STAINLESS, 0.9), glass, 0.0024)
        seats += [((c - width, c - 0.001), light), ((c + 0.001, c + width), light)]
    if full:
        passengers(m, seats, wide + 0.0024)
    for text, k in (("1", 1), ("2", len(bays) - 2)):
        c = (bays[k][0] + bays[k][1]) / 2
        painted(m, [(c - 0.0125, c + 0.0125, z0 + 0.0155, z0 + 0.0465, blue)], wide, 0.002)
        lettering(m, text, (c, z0 + 0.031), wide + 0.0028, WHITE)
    _ends(m, body, wide, (z0, top), bands)
    bellows(m, body, (z0 + 0.004, top + 0.006))
    arched_roof(m, body, wide - 0.001, (top, crown), roof, 0.14)
    for a, b in lengths(-body * 0.62, body * 0.62, 0.07):
        block(
            m,
            (a, b),
            (-0.03, 0.03),
            (crown - 0.003, crown + 0.009),
            shade(roof, 0.86),
            shade(roof, 1.12),
            tile=0.05,
        )
        for v in (-0.014, 0.014):
            flat(
                m, (a + 0.014, b - 0.014), (v - 0.009, v + 0.009), crown + 0.0094, shade(roof, 0.62)
            )


# From 1972 -------------------------------------------------------------------------------------


def _express(m: Model, full: bool, e: Era) -> None:
    """Today's coach: white with a ribbon of dark glass along it, a red line under the ribbon and
    red plug doors, digits for its class, and flat cooling units let into its roof."""
    _ribbon_coach(m, full, e, WHITE, (206, 44, 46), None)


def _ribbon_coach(m: Model, full: bool, e: Era, paint: RGB, band: RGB, name: str | None) -> None:
    h, wide = e.coach_half, e.wide
    _run(m, e, h)
    z0, top, crown = e.floor - 0.012, e.top, e.top + 0.024
    body = h - 0.006
    low, high = z0 + 0.079, top - 0.022
    roof, dark = (166, 170, 174), (40, 44, 52)
    glass = LIT if full or name is not None else (62, 76, 96)
    line = (z0 + 0.052, z0 + 0.065)
    bands = [
        (z0, line[0], paint),
        (line[0], line[1], band),
        (line[1], low, paint),
        (low, high, dark),
        (high, top, paint),
    ]
    foot = [(z0, line[0], paint)] if name is None else [(z0, line[0], band)]
    _far(m, body, wide, [*foot, *bands[1:]], (top, crown, roof))
    if not keeping_fine():
        return
    end = 0.054
    light = (low + 0.0052, high - 0.0062)
    seats = []
    count = 7
    bays = [
        (-body, -body + end),
        *lengths(-body + end, body - end, 2 * (body - end) / count + 1e-6),
        (body - end, body),
    ]
    for k, (a, b) in enumerate(bays):
        c, half = (a + b) / 2, (b - a) / 2
        for out in (1.0, -1.0):
            on_side(m, (a, b), (z0, top), out * wide, out, paint)
        painted(
            m,
            [(a, b, z0, z0 + UP * 1.2, shade(paint, 0.62)), (a, b, line[0], line[1], band), (a, b, line[0] - UP, line[0] - UP + HAIR, shade(band, 0.7)),
             (a, b, low, high, dark), (a, b, high + UP, high + UP + HAIR, shade(paint, 0.84))],
            wide,
        )  # fmt: skip
        if k in (0, len(bays) - 1):
            _door(m, c, (z0 + UP * 1.2, high + UP), light, wide, band, glass)
            continue
        width = half - 0.0046
        painted(
            m,
            [
                (c - width, c + width, light[0], light[1], glass),
                (c - width, c - width + ALONG * 2, light[1] - UP * 2, light[1], shade(glass, 1.6)),
            ],
            wide,
            0.0024,
        )
        seats += [((c - width, c - 0.001), light), ((c + 0.001, c + width), light)]
        painted(m, [(c, c + HAIR, light[0], light[1], shade(dark, 1.3))], wide, 0.003)
    if name is not None:
        diners(m, seats[2:], wide + 0.0024)
        a, b = bays[len(bays) // 2]
        lettering(m, name, ((a + b) / 2, z0 + 0.024), wide + 0.002, band, block=True, bold=True)
    else:
        if full:
            passengers(m, seats, wide + 0.0024)
        for text, k in (("1", 1), ("2", len(bays) - 2)):
            c = (bays[k][0] + bays[k][1]) / 2
            lettering(m, text, (c, z0 + 0.0285), wide + 0.002, (70, 74, 82), bold=True)
    _ends(m, body, wide, (z0, top), bands)
    bellows(m, body, (z0 + 0.006, top + 0.006), 0.038)
    arched_roof(m, body, wide - 0.001, (top, crown), roof, 0.1)
    for u in (-body * 0.58, body * 0.58):
        block(
            m,
            (u - 0.105, u + 0.105),
            (-0.05, 0.05),
            (crown - 0.006, crown + 0.0065),
            shade(roof, 0.84),
            shade(roof, 1.08),
            tile=0.055,
        )
        for c in (u - 0.06, u, u + 0.06):
            flat(m, (c - 0.022, c + 0.022), (-0.034, 0.034), crown + 0.0069, shade(roof, 0.5))
            for v in (-0.022, -0.0074, 0.0074, 0.022):
                flat(
                    m,
                    (c - 0.022, c + 0.022),
                    (v - 0.0022, v + 0.0022),
                    crown + 0.0073,
                    shade(roof, 0.86),
                )


COACHES = {5: _crimson, 6: _silver, 7: _express}


# The mail's and the dining car -----------------------------------------------------------------


def _mail(m: Model, full: bool, e: Era) -> None:
    """The mail's car in its purple: banded in gold at first, in stainless steel and then in white,
    an envelope and its name on both sides, a few sorting windows, and two wide doors, one open on
    cages of letters when it is loaded."""
    h, wide = e.coach_half, e.wide
    _run(m, e, h)
    purple = shade(PURPLE, 1.16)
    trim = {5: GILT, 6: STAINLESS, 7: WHITE}[e.generation]
    z0 = e.floor - (0.004 if e.generation == 5 else 0.008)
    top = e.top
    crown = top + 0.025
    body = h - 0.006
    roof = {5: (116, 112, 118), 6: (152, 154, 160), 7: (168, 170, 176)}[e.generation]
    line = (z0 + 0.05, z0 + 0.05 + (UP * 1.2 if e.generation == 5 else UP * 3))
    bands = [(z0, line[0], purple), (line[0], line[1], trim), (line[1], top, purple)]
    _far(m, body, wide, bands, (top, crown, roof))
    doors = (-body * 0.42, body * 0.42)
    with m.coarse():
        for u in doors[1:] if full else ():
            m.box(
                (u - 0.05, u + 0.05),
                (-wide - 0.001, wide + 0.001),
                (z0 + 0.01, top - 0.014),
                (226, 208, 170),
            )
    if not keeping_fine():
        return
    glass = LIT if full else GLASS
    bays = lengths(-body, body, 2 * body / 7 + 1e-6)
    for k, (a, b) in enumerate(bays):
        c, half = (a + b) / 2, (b - a) / 2
        for out in (1.0, -1.0):
            on_side(m, (a, b), (z0, top), out * wide, out, shade(purple, 0.99 + 0.03 * (k % 2)))
        patches: list[Patch] = [
            (a, b, z0, z0 + UP, shade(purple, 0.6)),
            (a, b, line[0], line[1], trim),
        ]
        if e.generation == 6:
            patches += _fluted((a, b), (z0 + UP, line[0]), shade(purple, 1.1))
        patches += [
            (a, b, top - UP * 2.2, top - UP * 2.2 + HAIR, trim),
            (a, a + HAIR, z0, top, shade(purple, 0.7)),
        ]
        painted(m, patches, wide)
        if k in (1, 5):
            _mail_door(
                m, c, half - 0.012, (z0 + UP, top - UP * 3), wide, purple, trim, full and k == 5
            )
        elif k in (2, 4):
            for at in (c - half * 0.46, c + half * 0.46):
                glazed(
                    m,
                    at,
                    half * 0.32,
                    (line[1] + 0.022, top - 0.0225),
                    wide,
                    shade(trim, 0.9),
                    glass,
                    0.0022,
                )
        elif k == 3:
            _envelope(m, (c, (line[1] + top) / 2 - 0.003), wide, trim)
    for out in (1.0, -1.0):
        for k in (2, 4):
            c = (bays[k][0] + bays[k][1]) / 2
            if (k == 2) == (out > 0):
                lettering(
                    m,
                    "MAIL",
                    (
                        c if out > 0 else -(bays[6 - k][0] + bays[6 - k][1]) / 2,
                        (z0 + line[0]) / 2 + 0.001,
                    ),
                    wide + 0.0026,
                    trim,
                    bold=True,
                    only=out,
                )
    _ends(m, body, wide, (z0, top), bands)
    bellows(m, body, (z0 + 0.004, top + 0.004))
    arched_roof(m, body, wide - 0.001, (top, crown), roof, 0.14)
    _roof_vents(m, [body * s for s in (-0.7, -0.35, 0.0, 0.35, 0.7)], crown, roof)


def _envelope(m: Model, at: tuple[float, float], wide: float, trim: RGB) -> None:
    """A letter painted on both sides, sealed in red."""
    (u, z), half, high = at, 0.034, 0.0235
    paper = (250, 244, 228)
    for out in (1.0, -1.0):
        v = out * (wide + 0.002)
        on_side(
            m,
            (u - half - ALONG, u + half + ALONG),
            (z - high - UP, z + high + UP),
            v,
            out,
            shade(trim, 0.66),
        )
        on_side(m, (u - half, u + half), (z - high, z + high), v + out * 0.0003, out, paper)
        for lean in (1.0, -1.0):
            fold: list[Vec3] = [(u + lean * half, v + out * 0.0006, z + high), (u + lean * half, v + out * 0.0006, z + high - 0.005),
                                (u, v + out * 0.0006, z - 0.0055), (u, v + out * 0.0006, z - 0.0005)]  # fmt: skip
            add(m, fold, (176, 162, 136), (0, out, 0))
        on_side(
            m,
            (u - 0.005, u + 0.005),
            (z - 0.0085, z + 0.0015),
            v + out * 0.0009,
            out,
            (206, 52, 46),
        )


def _mail_door(
    m: Model,
    at: float,
    half: float,
    z: tuple[float, float],
    wide: float,
    purple: RGB,
    trim: RGB,
    open_: bool,
) -> None:
    """A wide sliding door, shut, or open on cages stacked with letters and parcels."""
    z0, z1 = z
    if not open_:
        patches: list[Patch] = [
            (at - half, at + half, z0, z1, shade(purple, 0.5)),
            (
                at - half + ALONG,
                at + half - ALONG,
                z0 + UP * 0.6,
                z1 - UP * 0.6,
                shade(purple, 1.12),
            ),
        ]
        patches += [
            (at - half + ALONG * 2, at + half - ALONG * 2, low, low + HAIR, shade(purple, 0.8))
            for low in (z0 + (z1 - z0) * s for s in (0.25, 0.5, 0.75))
        ]
        patches.append(
            (at - half + ALONG * 2.4, at - half + ALONG * 2.4 + HAIR, z0 + 0.04, z0 + 0.066, trim)
        )
        painted(m, patches, wide, 0.002)
        return
    patches = [(at - half, at + half, z0, z1, (46, 36, 42))]
    papers = ((250, 244, 228), (236, 220, 188), (206, 168, 118), (222, 196, 160), (240, 208, 200))
    rows, columns = 5, 6
    for r in range(rows):
        low = z0 + UP + (z1 - z0 - UP) * r / rows
        for n in range(columns):
            u = at - half + ALONG * 1.4 + (2 * half - ALONG * 2.4) * n / columns
            if roll(r, n, 5) < 0.84:
                tall = UP * (1 + int(2.6 * roll(r, n)))
                patches.append(
                    (
                        u,
                        u + (2 * half - ALONG * 2.4) / columns - ALONG * 1.6,
                        low,
                        low + tall,
                        papers[int(5 * roll(n, r))],
                    )
                )
        patches.append(
            (at - half + ALONG, at + half - ALONG, low - UP, low - UP + HAIR, (150, 152, 160))
        )
    for n in range(0, columns + 1, 3):
        u = at - half + ALONG * 0.6 + (2 * half - ALONG * 1.6) * n / columns
        patches.append((u, u + HAIR, z0, z1 - UP * 2, (150, 152, 160)))
    painted(m, patches, wide, 0.002)


def steel_dining(m: Model, e: Era) -> None:
    """An express's dining car: umber and cream, then umber between bands of stainless steel, and
    today a bistro in white and umber; tables with lamps and white cloths at its windows, and its
    kitchen behind frosted panes at the back, its flue through the roof."""
    if e.generation == 7:
        _ribbon_coach(m, True, e, WHITE, (150, 88, 50), "BISTRO")
        return
    h, wide = e.coach_half, e.wide
    _run(m, e, h)
    silver = e.generation == 6
    z0, top, crown = e.floor - (0.006 if silver else 0.004), e.top, e.top + 0.026
    body = h - 0.006
    low, high = z0 + 0.062, top - (0.02 if silver else 0.0125)
    base, band = (STAINLESS, shade(UMBER, 1.04)) if silver else (UMBER, CREAM)
    roof = (150, 152, 156) if silver else (116, 112, 110)
    bands = [(z0, low, base), (low, high, band), (high, top, base)]
    _far(
        m,
        body,
        wide,
        [
            (z0, low, base),
            (low, low + 0.011, band),
            (low + 0.011, high - 0.009, LIT),
            (high - 0.009, high, band),
            (high, top, base),
        ],
        (top, crown, roof),
    )
    if not keeping_fine():
        return
    count = 9
    bays = lengths(-body, body, 2 * body / count + 1e-6)
    light = (low + 0.0105, high - 0.0095)
    tables = []
    for k, (a, b) in enumerate(bays):
        c, half = (a + b) / 2, (b - a) / 2
        for out in (1.0, -1.0):
            on_side(m, (a, b), (z0, top), out * wide, out, base)
        patches: list[Patch] = [(a, b, z0, z0 + UP, shade(base, 0.6)), (a, b, low, high, band)]
        if silver:
            patches += _fluted((a, b), (z0 + UP, low - UP * 0.5))
        patches += [(a, b, low - UP, low - UP + HAIR, GILT), (a, b, high, high + HAIR, GILT)]
        painted(m, patches, wide)
        if k < 2:
            for at in (c - half * 0.45, c + half * 0.45):
                glazed(
                    m,
                    at,
                    0.0105,
                    (light[0] + 0.012, light[1]),
                    wide,
                    shade(UMBER, 1.1),
                    (206, 216, 218),
                    0.0024,
                )
            continue
        width = half - 0.011
        glazed(m, c, width, light, wide, (92, 56, 44), LIT, 0.0024)
        tables += [((c - width, c - 0.0016), light), ((c + 0.0016, c + width), light)]
    diners(m, tables, wide + 0.0022)
    for text, k in (("DINING", 4), ("CAR", 5)):
        for out in (1.0, -1.0):
            spot = bays[k] if out > 0 else bays[count - 1 - k]
            c = (spot[0] + spot[1]) / 2
            if silver:
                half = 0.052 if text == "DINING" else 0.03
                on_side(
                    m,
                    (c - half, c + half),
                    (z0 + 0.0135, z0 + 0.0445),
                    out * (wide + 0.0018),
                    out,
                    shade(UMBER, 0.9),
                )
            lettering(m, text, (c, z0 + 0.029), wide + 0.0024, GILT, block=True, only=out)
    _ends(m, body, wide, (z0, top), bands)
    bellows(m, body, (z0 + 0.004, top + 0.004))
    arched_roof(m, body, wide - 0.001, (top, crown), roof, 0.13)
    _roof_vents(m, [body * s for s in (-0.2, 0.15, 0.5, 0.85)], crown, roof)
    for u in (bays[0][0] + 0.05, bays[1][1] - 0.04):
        turned(
            m,
            (u, 0.0, crown - 0.003),
            ((0.0085, 0.0), (0.0085, 0.015), (0.0118, 0.015), (0.0105, 0.02)),
            (IRONWORK, BRASS, shade(IRONWORK, 1.1)),
            sides=8,
            top=INSIDE,
        )


# A maglev's sections ---------------------------------------------------------------------------

# A maglev's own look, which the cars it pulls take on.
MAGLEV_WHITE: RGB = (236, 241, 246)
MAGLEV_TEAL: RGB = (0, 160, 170)
MAGLEV_BAND: RGB = (38, 46, 60)
LIT_WINDOW: RGB = (240, 212, 136)


def maglev_section(
    m: Model, good: Good | None, full: bool, half: float, wide: float, top: float
) -> None:
    """A car behind a maglev in the maglev's own look: a white body floating on a teal skirt over
    its guideway, a ribbon of dark glass along it with windows lit for those in it, plug doors at
    its ends; the mail's with an envelope and a wide door, and a dining section, `good` None, with
    its tables laid."""
    h, body, skirt, floor = half, half - 0.004, 0.06, 0.02
    mail = good == Good.MAIL
    accent = (138, 84, 170) if mail else (186, 108, 56) if good is None else MAGLEV_TEAL
    band = (top - 0.084, top - 0.03)
    lit = good is None or full
    glass = LIT_WINDOW if lit else (74, 92, 112)
    with m.coarse():
        m.box((-h + 0.03, h - 0.03), (-0.07, 0.07), (0.0, 0.03), (44, 42, 46))
        m.box((-h, h), (-wide, wide), (floor, skirt), MAGLEV_TEAL)
        m.box((-h, h), (-wide, wide), (skirt, band[0]), MAGLEV_WHITE)
        m.box(
            (-h, h),
            (-wide, wide),
            (band[0], band[1]),
            MAGLEV_BAND if mail or not lit else shade(LIT_WINDOW, 0.62),
        )
        m.box((-h, h), (-wide, wide), (band[1], top), MAGLEV_WHITE)
        if mail:
            m.box((-0.05, 0.05), (-wide - 0.001, wide + 0.001), (skirt + 0.01, band[1]), accent)
        if good is None:
            m.box(
                (-h, h), (-wide - 0.001, wide + 0.001), (band[0] - 0.018, band[0] - 0.004), accent
            )
        m.box((-h, h), (-wide, wide), (top, top + 0.018), shade(MAGLEV_WHITE, 0.96))
    if not keeping_fine():
        return
    for a, b in lengths(-h + 0.03, h - 0.03, 0.12):
        block(m, (a, b), (-0.066, 0.066), (0.0, floor), (52, 50, 54))
    end, count = 0.056, 7 if mail else 8
    bays = [
        (-body, -body + end),
        *lengths(-body + end, body - end, 2 * (body - end) / count + 1e-6),
        (body - end, body),
    ]
    light = (band[0] + 0.0062, band[1] - 0.0062)
    seats = []
    for k, (a, b) in enumerate(bays):
        c, reach = (a + b) / 2, (b - a) / 2
        for out in (1.0, -1.0):
            on_side(m, (a, b), (floor, top), out * wide, out, MAGLEV_WHITE)
        painted(
            m,
            [
                (a, b, floor, skirt, MAGLEV_TEAL), (a, b, floor, floor + UP, shade(MAGLEV_TEAL, 0.55)),
                (a, b, floor + 0.0165, floor + 0.0165 + HAIR, (150, 244, 246)), (a, b, skirt, skirt + HAIR, shade(MAGLEV_WHITE, 0.7)),
                (a, a + HAIR, floor, skirt, shade(MAGLEV_TEAL, 0.7)), (a, b, band[0] - 0.0115, band[0] - 0.0115 + UP, accent),
                (a, b, *band, MAGLEV_BAND), (a, b, band[0] + HAIR, band[0] + 2 * HAIR, shade(MAGLEV_BAND, 1.8)),
            ],
            wide,
            0.0004,
        )  # fmt: skip
        if k in (0, len(bays) - 1):
            _door(
                m,
                c,
                (skirt + UP, band[1] + UP * 1.6),
                light,
                wide,
                shade(MAGLEV_WHITE, 0.97),
                glass,
                0.003,
            )
            painted(
                m, [(c - 0.0205, c + 0.0205, skirt + UP, skirt + UP * 2.4, accent)], wide, 0.0052
            )
            continue
        if mail and k not in (1, len(bays) - 2):
            continue
        width = reach - 0.0042
        painted(
            m,
            [
                (c - width, c + width, *light, glass),
                (
                    c - width,
                    c - width + ALONG * 2,
                    light[1] - UP * 2,
                    light[1],
                    shade(glass, 1.3 if lit else 1.8),
                ),
            ],
            wide,
            0.003,
        )
        painted(m, [(c, c + HAIR, *light, shade(MAGLEV_BAND, 1.5))], wide, 0.0038)
        seats += [((c - width, c - 0.001), light), ((c + 0.001, c + width), light)]
    if good is None:
        diners(m, seats, wide + 0.0026)
        for out in (1.0, -1.0):
            for text, at in (("BIS", -0.0388), ("TRO", 0.0412)):
                spot = (out * at, (skirt + band[0]) / 2 - 0.006)
                lettering(m, text, spot, wide + 0.003, accent, bold=True, only=out)
    elif mail:
        _mail_door(m, 0.0, 0.048, (skirt + UP, band[1] + UP), wide + 0.002, accent, WHITE, full)
        for u in ((bays[3][0] + bays[3][1]) / 2, (bays[5][0] + bays[5][1]) / 2):
            _envelope(m, (u, (band[0] + band[1]) / 2 - 0.002), wide + 0.0016, accent)
            lettering(
                m, "MAIL", (u, (skirt + band[0]) / 2 - 0.006), wide + 0.003, accent, bold=True
            )
    else:
        if full:
            passengers(m, seats, wide + 0.0026)
        for out in (1.0, -1.0):
            for text, at in (("MAG", -0.0465), ("LEV", 0.0437)):
                spot = (out * at, (skirt + band[0]) / 2 - 0.006)
                lettering(m, text, spot, wide + 0.003, MAGLEV_TEAL, bold=True, only=out)
    _ends(
        m,
        body,
        wide,
        (floor, top),
        [
            (floor, skirt, MAGLEV_TEAL),
            (skirt, band[0], MAGLEV_WHITE),
            (band[0], band[1], MAGLEV_WHITE),
            (band[1], top, MAGLEV_WHITE),
        ],
    )
    bellows(m, body, (skirt, top + 0.002), 0.046)
    arched_roof(m, body, wide - 0.002, (top, top + 0.021), shade(MAGLEV_WHITE, 0.97), 0.1)
    for u in (-body * 0.5, body * 0.5):
        block(
            m,
            (u - 0.085, u + 0.085),
            (-0.04, 0.04),
            (top + 0.015, top + 0.0265),
            shade(MAGLEV_WHITE, 0.78),
            shade(MAGLEV_WHITE, 0.94),
            tile=0.045,
        )
        for c in (u - 0.048, u, u + 0.048):
            for v in (-0.02, 0.0, 0.02):
                flat(
                    m,
                    (c - 0.017, c + 0.017),
                    (v - 0.0062, v + 0.0062),
                    top + 0.0269,
                    (112, 124, 134),
                )
