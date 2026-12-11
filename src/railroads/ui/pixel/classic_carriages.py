"""The carriages of the third and fourth generations (railroads.ui.pixel.wagon_eras): from 1873
six-wheeled compartment coaches, green below and cream above, lined in gold, and from 1901 long
coaches on bogies in varnished brown, with top lights of coloured glass, a clerestory along the
roof and bellows between them; the mail's in its purple, which catches bags in a net as it runs;
and an express's dining car.

Sizes are in model cells, as in railroads.ui.pixel.trains: u along the track, v across it, z up
from the rails.
"""

import math

from railroads.sim.goods import Good
from railroads.ui.pixel.early_carriages import CREAM, GLASS, LIT, PURPLE, mail_catcher, sorting_door
from railroads.ui.pixel.models import RGB, Model, Vec3, keeping_fine, shade
from railroads.ui.pixel.wagon_bodies import (
    BRASS,
    BRIGHT_IRON,
    INSIDE,
    IRONWORK,
    Patch,
    chassis,
    frame_on_bogies,
    glazed,
    lengths,
    oil_lamp,
    painted,
)
from railroads.ui.pixel.wagon_eras import Era
from railroads.ui.pixel.wagon_letters import lettering
from railroads.ui.pixel.wagon_people import diners, passengers
from railroads.ui.pixel.wagon_shapes import add, block, flat, on_end, on_side, roll, skin, turned

GILT: RGB = (238, 196, 96)
UMBER: RGB = (136, 82, 54)
BELLOWS: RGB = (58, 52, 52)
MANSELL: RGB = (150, 92, 54)
COLOURED: tuple[RGB, ...] = ((188, 132, 60), (92, 138, 110), (172, 84, 66))


def classic_carriage(m: Model, good: Good, full: bool, e: Era) -> None:
    """A carriage of the third or fourth generation for passengers or mail."""
    if good == Good.MAIL:
        _mail(m, full, e)
    elif e.generation == 3:
        _compartments(m, full, e)
    else:
        _saloon(m, full, e)


def _run(m: Model, e: Era, h: float, paint: RGB) -> None:
    """What a carriage runs on: three axles on teak-centred wheels, and later two bogies."""
    if e.generation == 3:
        chassis(m, e, h, paint, (h * 0.66, 0.0, -h * 0.66))
    else:
        frame_on_bogies(m, e, h, paint, MANSELL)
        if keeping_fine():
            _underframe(m, e, h)


def _underframe(m: Model, e: Era, h: float) -> None:
    """Truss rods under the middle of a long coach, and between them its battery boxes and gas
    cylinders."""
    top, low = e.floor - 0.02, e.floor - 0.05
    span = h - 0.2
    for out in (1.0, -1.0):
        v = out * (e.wide - 0.018)
        for a, b, c, d in (
            (-span, top, -span * 0.4, low), (-span * 0.4, low, span * 0.4, low), (span * 0.4, low, span, top)
        ):  # fmt: skip
            thick = 0.0024
            rod: list[Vec3] = [
                (a, v, b - thick), (c, v, d - thick), (c, v, d + thick), (a, v, b + thick)
            ]  # fmt: skip
            add(m, rod, IRONWORK, (0, out, 0))
        for u in (-span * 0.4, span * 0.4):
            on_side(m, (u - 0.0024, u + 0.0024), (low, top), v, out, IRONWORK)
    block(m, (-0.05, 0.012), (-0.048, 0.048), (low + 0.006, top), (86, 70, 58), (112, 92, 76))
    block(m, (0.026, 0.07), (-0.04, 0.04), (low + 0.01, top), (84, 88, 92), (112, 116, 120))


def _far(
    m: Model,
    h: float,
    wide: float,
    z: tuple[float, float, float],
    colors: tuple[RGB, RGB, RGB],
    crown: float,
    glass: RGB | None = None,
) -> None:
    """A carriage far out: its lower and upper side, a band of windows along it and its roof."""
    z0, waist, z1 = z
    lower, upper, roof = colors
    with m.coarse():
        m.box((-h, h), (-wide, wide), (z0, waist), lower)
        m.box((-h, h), (-wide, wide), (waist, z1), upper)
        if glass is not None:
            band = (waist + (z1 - waist) * 0.2, z1 - (z1 - waist) * 0.2)
            m.box((-h + 0.01, h - 0.01), (-wide - 0.001, wide + 0.001), band, glass)
        m.box((-h, h), (-wide - 0.004, wide + 0.004), (z1, crown), roof)


def _ends(
    m: Model,
    body: float,
    wide: float,
    z: tuple[float, float, float],
    lower: RGB,
    upper: RGB,
    lining: RGB = GILT,
) -> None:
    """A carriage's two ends in its sides' colours, panelled, with steps up one of them."""
    z0, waist, z1 = z
    for out in (1.0, -1.0):
        end = out * body
        on_end(m, end, (-wide, wide), (z0, z1), out, lower)
        on_end(m, end + out * 0.0004, (-wide, wide), (waist, z1), out, upper)
        on_end(m, end + out * 0.0008, (-wide, wide), (waist - 0.0018, waist + 0.0026), out, lining)
        for v in (-wide, -wide * 0.36, wide * 0.36 - 0.0042, wide - 0.0042):
            on_end(m, end + out * 0.001, (v, v + 0.0042), (z0, z1), out, shade(lower, 0.66))
    for k in range(4):
        low = z0 + 0.014 + (z1 - z0 - 0.02) * k / 3
        block(m, (body, body + 0.006), (0.04, 0.056), (low, low + 0.003), BRIGHT_IRON)


def bellows(m: Model, h: float, z: tuple[float, float], wide: float = 0.034) -> None:
    """The leather bellows a passenger walks through from one long coach to the next, its folds
    showing."""
    z0, z1 = z[0], z[1] - 0.008
    for out in (1.0, -1.0):
        a, b = sorted((out * (h - 0.002), out * (h + 0.015)))
        block(m, (a, b), (-wide, wide), (z0, z1), BELLOWS, shade(BELLOWS, 1.5))
        for k in range(2):
            fold = tuple(sorted((out * (h + 0.0028 + 0.0062 * k), out * (h + 0.0034 + 0.0062 * k))))
            flat(m, fold, (-wide, wide), z1 + 0.0004, shade(BELLOWS, 0.7))
            for side in (1.0, -1.0):
                on_side(m, fold, (z0, z1), side * (wide + 0.0004), side, shade(BELLOWS, 1.6))
        on_end(
            m,
            out * (h + 0.0154),
            (-wide + 0.0055, wide - 0.0055),
            (z0 + 0.0055, z1 - 0.006),
            out,
            shade(BELLOWS, 0.66),
        )


def arched_roof(
    m: Model,
    h: float,
    wide: float,
    z: tuple[float, float],
    color: RGB,
    strips: float,
    hooded: float = 0.0,
) -> None:
    """A carriage's roof of boards under painted canvas, rounded over its sides, with rain strips
    across it, a gutter, and its ends curving down over `hooded` of its length."""
    eaves, crown = z
    half, arc = wide + 0.004, 8
    cuts: list[tuple[float, float, bool]] = []
    if hooded:
        for k in range(4, 0, -1):
            t = k / 4
            cuts.append((-h + hooded - (hooded + 0.003) * t, math.sqrt(1 - (t * 0.93) ** 2), False))
    else:
        cuts.append((-h - 0.004, 0.94, False))
    inner = lengths(-h + hooded, h - hooded, strips)
    cuts.append((-h + hooded, 1.0, False))
    for k, (_, b) in enumerate(inner):
        if k + 1 < len(inner):
            cuts += [(b - 0.002, 1.0, False), (b + 0.002, 1.0, True)]
    cuts.append((h - hooded, 1.0, False))
    cuts += [(-u, rise, False) for u, rise, _ in reversed(cuts[: 4 if hooded else 1])]
    sections = []
    for u, rise, _ in cuts:
        points = []
        for j in range(arc + 1):
            angle = math.pi * j / arc
            points.append(
                (half * math.cos(angle), eaves + (crown - eaves) * rise * math.sin(angle) ** 0.8)
            )
        sections.append((u, points))

    def paint(i: int, j: int) -> RGB:
        if cuts[i + 1][2]:
            return shade(color, 1.16)
        return shade(color, (0.94 if j in (3, 4) else 1.0) * (0.97 + 0.06 * roll(i, j)))

    skin(m, sections, paint)
    for a, b in lengths(-h, h, 0.07):
        for out in (1.0, -1.0):
            gutter = tuple(sorted((out * half, out * (half + 0.0016))))
            block(
                m,
                (a, b),
                gutter,
                (eaves - 0.0036, eaves + 0.0012),
                shade(color, 0.5),
                shade(color, 0.76),
            )


def _handles(m: Model, at: float, wide: float, z: float) -> None:
    """A door's brass handle and the rail beside it."""
    painted(
        m,
        [
            (at, at + 0.0052, z - 0.0016, z + 0.0016, BRASS),
            (at + 0.0075, at + 0.0092, z - 0.002, z + 0.021, BRASS),
        ],
        wide,
        0.0046,
    )


# From 1873 --------------------------------------------------------------------------------------


def _compartments(m: Model, full: bool, e: Era) -> None:
    """A six-wheeled coach of five compartments, green below and cream above, every panel lined in
    gold: a door with a drop light in each, its class on it, between two quarter lights, a step
    board along both sides, gas lamps on a white-lead roof."""
    h, wide = e.coach_half, e.wide
    green, cream = (58, 116, 78), (240, 226, 184)
    _run(m, e, h, (60, 56, 54))
    z0, top, crown = e.floor + 0.002, e.top, e.top + 0.027
    waist, body = z0 + 0.054, h - 0.005
    roof = (176, 174, 166)
    glass = LIT if full else GLASS
    _far(m, body, wide, (z0, waist, top), (green, cream, roof), crown, glass)
    if not keeping_fine():
        return
    light = (waist + 0.0115, top - 0.0135)
    seats = []
    for k, (a, b) in enumerate(lengths(-body, body, 2 * body / 5 + 1e-6)):
        c, dark = (a + b) / 2, shade(green, 0.62)
        for out in (1.0, -1.0):
            on_side(m, (a, b), (z0, top), out * wide, out, green)
        patches: list[Patch] = [
            (a, b, waist, top, cream), (a, b, z0, z0 + 0.0055, dark),
            (a, b, waist - 0.0014, waist + 0.0026, GILT), (a, b, top - 0.0042, top - 0.0018, GILT),
        ]  # fmt: skip
        for at, half in ((c, 0.0135), (c - 0.0385, 0.0125), (c + 0.0385, 0.0125)):
            patches.append((at - half, at + half, z0 + 0.0095, waist - 0.0065, GILT))
            patches.append(
                (
                    at - half + 0.0024,
                    at + half - 0.0024,
                    z0 + 0.0122,
                    waist - 0.0092,
                    shade(green, 1.1),
                )
            )
        for at in (a, c - 0.0205, c + 0.0205, b):
            patches.append((max(a, at - 0.0012), min(b, at + 0.0012), z0, top, shade(green, 0.5)))
        patches.append((c - 0.0115, c + 0.0115, top - 0.0105, top - 0.0065, shade(green, 0.9)))
        painted(m, patches, wide)
        for at, half in ((c, 0.0122), (c - 0.0385, 0.0112), (c + 0.0385, 0.0112)):
            glazed(
                m,
                at,
                half,
                light,
                wide,
                shade(green, 1.1) if at == c else (176, 118, 66),
                glass,
                0.0022,
            )
            seats.append(((at - half, at + half), light))
        _handles(m, c + 0.0135, wide, waist - 0.0105)
        lettering(
            m,
            "1" if k in (1, 2, 3) else "3",
            (c, (z0 + waist) / 2),
            wide + 0.0028,
            GILT,
            block=True,
        )
        oil_lamp(m, c, crown - 0.001, (122, 118, 112))
    if full:
        passengers(m, seats, wide + 0.002)
    _ends(m, body, wide, (z0, waist, top), green, cream)
    for out in (1.0, -1.0):
        for v in (-0.035, 0.035):
            end = out * body
            on_end(
                m,
                end + out * 0.0014,
                (v - 0.0185, v + 0.0185),
                (light[0] - 0.003, light[1] + 0.003),
                out,
                (176, 118, 66),
            )
            on_end(m, end + out * 0.0018, (v - 0.015, v + 0.015), light, out, glass)
    arched_roof(m, body, wide, (top, crown), roof, 0.1, 0.034)
    _step_boards(m, e, body)


def _step_boards(m: Model, e: Era, body: float) -> None:
    """Two boards along both sides to step up from, the lower in lengths between the wheels."""
    wide = e.wide
    for a, b in lengths(-body + 0.01, body - 0.01, 0.06):
        for out in (1.0, -1.0):
            board = tuple(sorted((out * (wide - 0.009), out * (wide + 0.0025))))
            low = e.floor - 0.0215
            block(m, (a, b), board, (low, low + 0.0042), (120, 92, 66), (170, 136, 100))


# From 1901 --------------------------------------------------------------------------------------


def _saloon(m: Model, full: bool, e: Era) -> None:
    """A long coach on bogies in varnished brown lined in gold: eight wide windows under top lights
    of coloured glass, a door at each end, a clerestory lit by little windows along the roof, and
    bellows at both ends."""
    h, wide = e.coach_half, e.wide
    brown = (172, 98, 50)
    _run(m, e, h, (58, 54, 54))
    z0, top, crown = e.floor + 0.002, e.top, e.top + 0.016
    waist, body = z0 + 0.052, h - 0.006
    roof = (120, 116, 114)
    glass = LIT if full else GLASS
    _far(m, body, wide, (z0, waist, top), (brown, brown, roof), crown, glass)
    _clerestory(m, body, (crown - 0.004, crown + 0.0235), roof)
    if not keeping_fine():
        return
    door = 0.048
    light = (waist + 0.0075, top - 0.0285)
    seats = []
    bays = [
        (-body, -body + door),
        *lengths(-body + door, body - door, 2 * (body - door) / 8 + 1e-6),
        (body - door, body),
    ]
    for k, (a, b) in enumerate(bays):
        c, half = (a + b) / 2, (b - a) / 2
        at_end = k in (0, len(bays) - 1)
        for out in (1.0, -1.0):
            on_side(m, (a, b), (z0, top), out * wide, out, shade(brown, 0.98 + 0.06 * roll(k)))
        dark = shade(brown, 0.55)
        patches: list[Patch] = [
            (a, b, z0, z0 + 0.006, dark), (a, b, waist - 0.0014, waist + 0.0026, GILT),
            (a, b, top - 0.0142, top, shade(brown, 0.72)), (a, b, top - 0.0166, top - 0.0142, GILT),
        ]  # fmt: skip
        if at_end:
            patches += [
                (c - 0.0165, c + 0.0165, z0 + 0.005, top - 0.016, dark),
                (c - 0.0145, c + 0.0145, z0 + 0.007, top - 0.018, shade(brown, 1.1)),
                (c - 0.0105, c + 0.0105, z0 + 0.0125, waist - 0.008, dark),
                (c - 0.0085, c + 0.0085, z0 + 0.0145, waist - 0.01, brown),
            ]
            painted(m, patches, wide)
            glazed(m, c, 0.0095, light, wide, GILT, glass, 0.0024)
            _handles(m, c + 0.0085, wide, waist - 0.008)
            _coach_steps(m, c, wide, e.floor)
            continue
        patches += [
            (a + 0.005, b - 0.005, z0 + 0.0105, waist - 0.0075, GILT),
            (a + 0.0072, b - 0.0072, z0 + 0.0132, waist - 0.0102, shade(brown, 1.12)),
            (a, a + 0.0014, z0, top, dark),
        ]
        painted(m, patches, wide)
        width = half - 0.0115
        glazed(m, c, width, light, wide, shade(brown, 1.3), glass, 0.0024)
        seats += [((c - width, c), light), ((c, c + width), light)]
        over = (light[1] + 0.0046, light[1] + 0.0112)
        tops: list[Patch] = [(c - width, c + width, over[0] - 0.0012, over[1] + 0.0012, dark)]
        for n in range(4):
            p = c - width + 2 * width * n / 4
            tint = COLOURED[(n + k) % 3]
            tops.append(
                (
                    p + 0.0008,
                    p + width / 2 - 0.0008,
                    over[0],
                    over[1],
                    shade(tint, 1.25 if full else 0.9),
                )
            )
        painted(m, tops, wide, 0.0024)
    if full:
        passengers(m, seats, wide + 0.0022)
    _ends(m, body, wide, (z0, waist, top), brown, shade(brown, 1.06))
    bellows(m, body, (z0 + 0.002, top - 0.004))
    arched_roof(m, body, wide, (top, crown), roof, 0.13)
    _clerestory_windows(m, body, (crown - 0.004, crown + 0.0235), roof, full)


def _coach_steps(m: Model, at: float, wide: float, floor: float) -> None:
    for low, reach in ((floor - 0.015, 0.0015), (floor - 0.034, 0.003)):
        for out in (1.0, -1.0):
            v = tuple(sorted((out * (wide - 0.012), out * (wide + reach))))
            block(m, (at - 0.0145, at + 0.0145), v, (low, low + 0.0034), IRONWORK, (176, 150, 118))


CLERESTORY = 0.036


def _clerestory(m: Model, h: float, z: tuple[float, float], color: RGB) -> None:
    """The raised deck along a coach's roof, far out."""
    with m.coarse():
        m.box((-h + 0.03, h - 0.03), (-CLERESTORY, CLERESTORY), z, shade(color, 1.1))


def _clerestory_windows(m: Model, h: float, z: tuple[float, float], color: RGB, lit: bool) -> None:
    """The raised deck along a coach's roof: its low sides a row of little windows, its own arched
    top coming down over both ends, and ventilators along it."""
    z0, z1 = z
    eaves = z1 - 0.0075
    span = h - 0.034
    for k, (a, b) in enumerate(lengths(-span, span, 0.045)):
        for out in (1.0, -1.0):
            on_side(m, (a, b), (z0, eaves), out * CLERESTORY, out, shade(color, 0.62))
            for c in ((a * 3 + b) / 4, (a + b * 3) / 4):
                glass = (236, 204, 130) if lit else (116, 134, 146)
                on_side(m, (c - 0.0074, c + 0.0074), (z0 + 0.0085, eaves - 0.0008), out * (CLERESTORY + 0.0004), out,
                        shade(glass, 0.94 + 0.12 * roll(k, int(c * 997))))  # fmt: skip
    half = CLERESTORY + 0.0036
    cuts = [(-h + 0.004, 0.0, z0 + 0.004), (-h + 0.018, 0.6, eaves - 0.004), (-span, 0.9, eaves)]
    middle = lengths(-span, span, 0.12)
    sections = []
    stations = [
        *cuts,
        *[(b, 1.0, eaves) for _, b in middle[:-1]],
        *[(-u, r, low) for u, r, low in reversed(cuts)],
    ]
    for u, rise, low in stations:
        points = [
            (half * math.cos(math.pi * j / 6), low + 0.0085 * rise * math.sin(math.pi * j / 6))
            for j in range(7)
        ]
        sections.append((u, points))
    skin(
        m, sections, lambda i, j: shade(color, 1.06 * (0.97 + 0.06 * roll(i, j, 4))), (False, False)
    )
    for k in range(7):
        u = -span * 0.86 + 2 * span * 0.86 * k / 6
        turned(m, (u, 0.0, z1 - 0.001), ((0.0062, 0.0), (0.0062, 0.004), (0.0078, 0.0045), (0.005, 0.008)),
               (shade(color, 0.7), shade(color, 0.9), shade(color, 0.8)), sides=7, top=shade(color, 1.2))  # fmt: skip


# The mail's and the dining car ------------------------------------------------------------------


def _mail(m: Model, full: bool, e: Era) -> None:
    """A travelling post office in the mail's purple lined in gold: its name in gold letters, small
    windows high up to sort by, a wide door in the middle open on the pigeonholes when there are
    letters, a letter box, and a net on an iron arm at one end to catch bags on the run."""
    h, wide = e.coach_half, e.wide
    purple = shade(PURPLE, 1.12)
    _run(m, e, h, (60, 50, 66))
    z0, top = e.floor + 0.002, e.top
    crown = top + (0.027 if e.generation == 3 else 0.028)
    waist, body = z0 + 0.054, h - 0.005
    roof = (168, 164, 166) if e.generation == 3 else (116, 112, 118)
    _far(m, body, wide, (z0, waist, top), (purple, shade(purple, 0.86), roof), crown)
    with m.coarse():
        m.box((-body, body), (-wide - 0.001, wide + 0.001), (waist, waist + 0.007), GILT)
        if full:
            m.box(
                (-0.036, 0.036),
                (-wide - 0.0015, wide + 0.0015),
                (z0 + 0.01, top - 0.012),
                (226, 208, 170),
            )
    if not keeping_fine():
        return
    count = 5 if e.generation == 3 else 7
    glass = LIT if full else GLASS
    bays = lengths(-body, body, 2 * body / count + 1e-6)
    for k, (a, b) in enumerate(bays):
        c, half, dark = (a + b) / 2, (b - a) / 2, shade(purple, 0.6)
        for out in (1.0, -1.0):
            on_side(m, (a, b), (z0, top), out * wide, out, shade(purple, 0.98 + 0.05 * roll(k)))
        patches: list[Patch] = [
            (a, b, z0, z0 + 0.0055, dark), (a, b, top - 0.0058, top - 0.0032, GILT),
        ]  # fmt: skip
        if k == count // 2:
            painted(m, patches, wide)
            sorting_door(m, (c, half - 0.002), (z0 + 0.006, top - 0.0075), wide, full)
            continue
        patches += [
            (a, b, waist - 0.0014, waist + 0.0026, GILT), (a, a + 0.0018, z0, top, dark), (b - 0.0018, b, z0, top, dark),
            (a + 0.0052, b - 0.0052, z0 + 0.0095, waist - 0.0065, shade(purple, 0.74)),
            (a + 0.0072, b - 0.0072, z0 + 0.0116, waist - 0.0086, shade(purple, 1.06)),
        ]  # fmt: skip
        painted(m, patches, wide)
        for at in (c - half * 0.46, c + half * 0.46):
            glazed(m, at, half * 0.3, (waist + 0.0185, top - 0.0125), wide, GILT, glass, 0.0022)
        if k == count // 2 - 1:
            box = (c - 0.013, c + 0.013, z0 + 0.0205, z0 + 0.0325)
            slot = (c - 0.0095, c + 0.0095, z0 + 0.0256, z0 + 0.0288, (44, 30, 48))
            painted(m, [(*box, BRASS), slot], wide, 0.003)
    for out in (1.0, -1.0):
        begin = len(m.faces)
        u = out * (bays[count // 2 + 1][0] + bays[count // 2 + 1][1]) / 2
        lettering(
            m, "MAIL", (u, (z0 + waist) / 2 + 0.001), wide + 0.0034, GILT, block=True, bold=True
        )
        m.faces[begin:] = [face for face in m.faces[begin:] if face.normal[1] * out > 0]
    _ends(m, body, wide, (z0, waist, top), purple, shade(purple, 0.94))
    mail_catcher(m, body, wide, z0)
    if e.generation == 3:
        arched_roof(m, body, wide, (top, crown), roof, 0.1, 0.034)
        _step_boards(m, e, body)
    else:
        arched_roof(m, body, wide, (top, crown), roof, 0.13)
        bellows(m, body, (z0 + 0.002, top - 0.004))
    for a, b in bays[::2]:
        oil_lamp(m, (a + b) / 2, crown - 0.001, (118, 112, 116))


def classic_dining(m: Model, e: Era) -> None:
    """An express's dining car, umber below and cream above, lined in gold: tables with lamps and
    white cloths at its wide windows, its trade in gold letters under them, and at the back the
    kitchen behind frosted panes, its stovepipe smoking through the roof."""
    h, wide = e.coach_half, e.wide
    _run(m, e, h, (64, 54, 48))
    z0, top = e.floor + 0.002, e.top
    crown = top + (0.027 if e.generation == 3 else 0.016)
    waist, body = z0 + 0.05, h - 0.005
    roof = (178, 174, 164) if e.generation == 3 else (122, 116, 112)
    _far(m, body, wide, (z0, waist, top), (UMBER, CREAM, roof), crown, LIT)
    if e.generation == 4:
        _clerestory(m, body, (crown - 0.004, crown + 0.0235), roof)
    if not keeping_fine():
        return
    count = 5 if e.generation == 3 else 7
    bays = lengths(-body, body, 2 * body / count + 1e-6)
    light = (waist + 0.0085, top - 0.0125)
    tables = []
    for k, (a, b) in enumerate(bays):
        c, half, dark = (a + b) / 2, (b - a) / 2, shade(UMBER, 0.6)
        for out in (1.0, -1.0):
            on_side(m, (a, b), (z0, top), out * wide, out, UMBER)
        patches: list[Patch] = [
            (a, b, waist, top, CREAM), (a, b, z0, z0 + 0.0055, dark),
            (a, b, waist - 0.0014, waist + 0.0028, GILT), (a, b, top - 0.0046, top - 0.0018, GILT),
            (a + 0.0055, b - 0.0055, z0 + 0.0095, waist - 0.0065, GILT),
            (a + 0.0078, b - 0.0078, z0 + 0.0122, waist - 0.0092, shade(UMBER, 1.12)),
        ]  # fmt: skip
        painted(m, patches, wide)
        if k == 0:
            for at in (c - half * 0.42, c + half * 0.42):
                pane = (light[0] + 0.012, light[1])
                glazed(m, at, 0.0095, pane, wide, shade(UMBER, 1.1), (206, 214, 214), 0.0024)
            continue
        width = half - 0.0095
        glazed(m, c, width, light, wide, shade(UMBER, 1.1), LIT, 0.0024)
        painted(m, [(c - 0.0013, c + 0.0013, light[0], light[1], shade(UMBER, 1.1))], wide, 0.0036)
        tables += [((c - width, c - 0.0016), light), ((c + 0.0016, c + width), light)]
    diners(m, tables, wide + 0.0018)
    for text, n in (("DINING", count // 2), ("CAR", count // 2 + 1)):
        for out in (1.0, -1.0):
            begin = len(m.faces)
            at = (bays[n][0] + bays[n][1]) / 2
            lettering(
                m,
                text,
                (at if out > 0 else -at, (z0 + waist) / 2 + 0.001),
                wide + 0.0034,
                GILT,
                block=True,
            )
            m.faces[begin:] = [face for face in m.faces[begin:] if face.normal[1] * out > 0]
    _ends(m, body, wide, (z0, waist, top), UMBER, CREAM)
    if e.generation == 3:
        arched_roof(m, body, wide, (top, crown), roof, 0.1, 0.034)
        _step_boards(m, e, body)
        for a, b in bays[1:]:
            oil_lamp(m, (a + b) / 2, crown - 0.001, (122, 118, 112))
    else:
        bellows(m, body, (z0 + 0.002, top - 0.004))
        arched_roof(m, body, wide, (top, crown), roof, 0.13)
        _clerestory_windows(m, body, (crown - 0.004, crown + 0.0235), roof, True)
    pipe = (bays[0][0] + bays[0][1]) / 2
    high = crown - 0.004 if e.generation == 3 else crown + 0.0195
    turned(m, (pipe, 0.0, high), ((0.0082, 0.0), (0.0082, 0.022), (0.0118, 0.022), (0.0105, 0.028)),
           (IRONWORK, shade(IRONWORK, 1.2), shade(IRONWORK, 1.1)), sides=8, top=INSIDE)  # fmt: skip
