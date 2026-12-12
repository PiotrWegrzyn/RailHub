"""What wagons and carriages of every age are built of: frames on wheels, planked sides, decks,
canvas roofs, windows, and the letters painted on them. The wheels run on the rails, and all that
hangs under a wagon stays within its sides.

Sizes are in model cells, as in railroads.ui.pixel.trains: u along the track, v across it, z up
from the rails.
"""

import math
from collections.abc import Sequence

from railroads.ui.pixel.models import RGB, Model, Vec3, keeping_fine, shade
from railroads.ui.pixel.wagon_eras import Era
from railroads.ui.pixel.wagon_shapes import (
    add,
    block,
    brace,
    circle,
    flat,
    ledge,
    on_end,
    on_side,
    pieces,
    roll,
    rolled,
    skin,
    turned,
)

TIMBER: RGB = (128, 98, 70)
DECK: RGB = (124, 98, 72)
INSIDE: RGB = (70, 56, 44)
IRONWORK: RGB = (88, 84, 82)
WHEEL: RGB = (122, 114, 106)
WELL: RGB = (40, 36, 34)
BRIGHT_IRON: RGB = (146, 140, 132)
BRASS: RGB = (206, 162, 70)
CHALK: RGB = (206, 200, 184)
STEEL_FRAME: RGB = (74, 70, 70)
PRESSED: RGB = (116, 112, 110)

# How far from the middle the wheels run, over the rails, and half how thick they are; and how
# far within a wagon's sides its solebars stand, with room for the guards and boxes of its axles.
TREAD = 0.0465
THICK = 0.0055
SOLE_WITHIN = 0.0095
# How far from a car's end a bogie's middle lies, and from that middle its two axles.
BOGIE_IN = 0.115
BOGIE_BASE = 0.045

# A patch on a side: from where to where along it and up it, and its colour.
type Patch = tuple[float, float, float, float, RGB]


def mixed(a: RGB, b: RGB, share: float) -> RGB:
    """`a` with `share` of the way to `b`."""
    return (
        round(a[0] + (b[0] - a[0]) * share),
        round(a[1] + (b[1] - a[1]) * share),
        round(a[2] + (b[2] - a[2]) * share),
    )


def lengths(u0: float, u1: float, longest: float) -> list[tuple[float, float]]:
    return pieces((u0, u1), longest)


def chassis(
    m: Model,
    e: Era,
    h: float,
    paint: RGB,
    axles: tuple[float, ...] | None = None,
    sunk: float = 0.0,
) -> None:
    """A frame of timber, or from the fourth generation on of steel, on spoked wheels, or later on
    bogies: solebars and headstocks `sunk` under the floor, the wheels on the rails inside them, each axle in an iron
    guard under a leaf spring, a hand brake along one side, buffers, hooks and a chain."""
    if e.bogies:
        frame_on_bogies(m, e, h, STEEL_FRAME, PRESSED)
        return
    start = len(m.faces)
    steel = e.generation >= 4
    h, paint = h + e.less, STEEL_FRAME if steel else paint
    r, top, sole = e.wheel, e.floor - sunk, e.wide - SOLE_WITHIN
    low = top - 0.02
    axles = axles or (h * 0.58, -h * 0.58)
    with m.coarse():
        m.box((-h, h), (-sole, sole), (low, top), paint)
        for u in axles:
            for v in (TREAD, -TREAD):
                m.box(
                    (u - r * 0.9, u + r * 0.9), (v - THICK, v + THICK), (0.0, 2 * r), (70, 64, 60)
                )
    if keeping_fine():
        for u in axles:
            if e.spoked:
                spoked_pair(m, u, r, spokes=5 if steel else 4)
            else:
                disc_pair(m, u, r, PRESSED)
        for a, b in lengths(-h, h, 0.07):
            for out in (1.0, -1.0):
                tint = shade(paint, 0.92 + 0.12 * roll(int(a * 1000), int(out)))
                on_side(m, (a, b), (low, top), out * sole, out, tint)
                on_side(
                    m, (a, b), (low, low + 0.004), out * (sole + 0.0004), out, shade(paint, 0.66)
                )
                if steel:
                    flange = (top - 0.0046, top)
                    on_side(m, (a, b), flange, out * (sole + 0.0004), out, shade(paint, 1.34))
        for end, out in ((h, 1.0), (-h, -1.0)):
            face = (-e.wide * 0.96, e.wide * 0.96)
            on_end(m, end, face, (low - 0.001, top), out, shade(paint, 0.9))
        for u in axles:
            for out in (1.0, -1.0):
                axle_guard(m, u, r, low, sole + 0.0012, out)
        brake_gear(m, axles, r, low, sole + 0.0052)
        drawgear(m, e, h, low, top)
    if e.less:
        m.move(start, -e.less, 0.0)


def frame_on_bogies(
    m: Model,
    e: Era,
    h: float,
    paint: RGB,
    wheels: RGB | None = None,
    sprung: RGB | None = None,
    solebars: bool = True,
) -> None:
    """The frame of a long car riding on two bogies: headstocks, buffers, hooks and, unless a
    deeper beam along its sides hides them, solebars."""
    top, sole = e.floor, e.wide - SOLE_WITHIN
    low = top - 0.02
    with m.coarse():
        m.box((-h, h), (-sole, sole), (low, top), paint)
    for at in (h - BOGIE_IN, -h + BOGIE_IN):
        bogie(m, e, at, low, shade(IRONWORK, 0.8), wheels, sprung)
    if not keeping_fine():
        return
    for a, b in lengths(-h, h, 0.07) if solebars else ():
        for out in (1.0, -1.0):
            on_side(m, (a, b), (low, top), out * sole, out, paint)
            on_side(m, (a, b), (low, low + 0.0036), out * (sole + 0.0004), out, shade(paint, 0.66))
            on_side(m, (a, b), (top - 0.0046, top), out * (sole + 0.0004), out, shade(paint, 1.24))
    for end, out in ((h, 1.0), (-h, -1.0)):
        on_end(m, end, (-e.wide * 0.96, e.wide * 0.96), (low - 0.001, top), out, shade(paint, 0.9))
    drawgear(m, e, h, low, top)


def spoked_pair(m: Model, u: float, r: float, color: RGB = WHEEL, spokes: int = 4) -> None:
    """The two wheels of an axle at `u`: a tyre, spokes showing the dark between them and a hub,
    on the side that shows."""
    ring, _ = circle(12)
    for out in (1.0, -1.0):
        v = out * TREAD
        rolled(m, (u, v, r), ((r, -THICK), (r, THICK)), (shade(BRIGHT_IRON, 0.9),), sides=12)
        face = v + out * THICK
        for share, lift, tint in ((1.0, 0.0, shade(BRIGHT_IRON, 1.04)), (0.8, 0.0005, WELL)):
            disc: list[Vec3] = [
                (u + r * share * c, face + out * lift, r + r * share * s) for c, s in ring[:-1]
            ]
            add(m, disc, tint, (0, out, 0))
        far = r * 0.84
        for k in range(spokes):
            turn = math.pi * (k + 0.5) / spokes
            du, dz = math.cos(turn) * far, math.sin(turn) * far
            near = face + out * 0.0009
            brace(m, (u - du, r - dz), (u + du, r + dz), 0.0052, near, out, shade(color, 1.1))
        hub: list[Vec3] = [
            (u + r * 0.24 * c, face + out * 0.0012, r + r * 0.24 * s) for c, s in ring[:-1:2]
        ]
        add(m, hub, shade(BRIGHT_IRON, 1.1), (0, out, 0))


def disc_pair(m: Model, u: float, r: float, color: RGB, rim: RGB = BRIGHT_IRON) -> None:
    """The two wheels of an axle at `u` with solid centres, of wood or pressed steel: a tyre, the
    disc, darker where it dishes in, and a hub."""
    ring, _ = circle(12)
    for out in (1.0, -1.0):
        v = out * TREAD
        rolled(m, (u, v, r), ((r, -THICK), (r, THICK)), (shade(rim, 0.9),), sides=12)
        face = v + out * THICK
        for share, lift, tint, step in (
            (1.0, 0.0, shade(rim, 1.04), 1), (0.82, 0.0004, shade(color, 0.7), 1), (0.72, 0.0008, color, 1),
            (0.36, 0.0012, shade(color, 0.72), 2), (0.2, 0.0015, shade(rim, 1.1), 2),
        ):  # fmt: skip
            disc: list[Vec3] = [
                (u + r * share * c, face + out * lift, r + r * share * s) for c, s in ring[:-1:step]
            ]
            add(m, disc, tint, (0, out, 0))


def bogie(
    m: Model,
    e: Era,
    at: float,
    low: float,
    paint: RGB,
    wheels: RGB | None = None,
    sprung: RGB | None = None,
) -> None:
    """A bogie under one end of a car, `at` its middle, hung under the frame `low` over the rails:
    two axles in a side frame that dips between them, axle boxes with coil springs over them, and
    its bolster's leaf springs in the dip. Its wheels have spokes, or solid centres in `wheels`."""
    r, far = e.wheel, e.wide - SOLE_WITHIN + 0.0018
    axles = (at + BOGIE_BASE, at - BOGIE_BASE)
    with m.coarse():
        m.box((at - 0.078, at + 0.078), (-far, far), (r - 0.008, r + 0.012), shade(paint, 0.8))
        for u in axles:
            for v in (TREAD, -TREAD):
                m.box(
                    (u - r * 0.9, u + r * 0.9), (v - THICK, v + THICK), (0.0, 2 * r), (70, 64, 60)
                )
    if not keeping_fine():
        return
    for u in axles:
        if wheels is None:
            spoked_pair(m, u, r, spokes=5)
        else:
            disc_pair(m, u, r, wheels)
    light, coil = shade(paint, 1.25), sprung or (150, 140, 92)
    block(m, (at - 0.018, at + 0.018), (-0.03, 0.03), (r * 0.9, low), shade(paint, 0.7))
    for out in (1.0, -1.0):
        v = out * (far - 0.004)
        for a, b, z0, z1 in (
            (at - 0.079, at - 0.02, r + 0.0025, r + 0.0135), (at + 0.02, at + 0.079, r + 0.0025, r + 0.0135),
            (at - 0.0205, at + 0.0205, r - 0.0075, r + 0.0015),
        ):  # fmt: skip
            ledge(m, (a, b), v, 0.004, (z0, z1), out, paint, light, ends=True)
        for k in range(3):
            leaf = r + 0.002 + 0.0042 * k
            on_side(
                m, (at - 0.015 + 0.003 * k, at + 0.015 - 0.003 * k), (leaf, leaf + 0.003), v + out * 0.0042, out,
                shade(BRIGHT_IRON, 0.8 + 0.12 * k),
            )  # fmt: skip
        for u in axles:
            ledge(
                m, (u - 0.0085, u + 0.0085), v, 0.0062, (r - 0.009, r + 0.0065), out, (122, 110, 98),
                (160, 146, 130), ends=True,
            )  # fmt: skip
            on_side(
                m, (u - 0.004, u + 0.004), (r - 0.0055, r - 0.001), v + out * 0.0066, out, light
            )
            on_side(
                m,
                (u - 0.0062, u + 0.0062),
                (r + 0.0135, low),
                v + out * 0.0026,
                out,
                shade(coil, 0.6),
            )
            turns = max(2, int((low - r - 0.0135) / 0.0048))
            for k in range(turns):
                at_ = r + 0.0145 + (low - r - 0.0135) * k / turns
                on_side(
                    m, (u - 0.0062, u + 0.0062), (at_, at_ + 0.0024), v + out * 0.0029, out, coil
                )


def axle_guard(m: Model, u: float, r: float, low: float, far: float, out: float) -> None:
    """The iron guard `far` out round one end of an axle hanging from the solebar, its axle box, and
    the leaf spring over it."""
    v = out * far
    for lean in (1.0, -1.0):
        brace(
            m,
            (u + lean * 0.021, low + 0.001),
            (u + lean * 0.0075, r - 0.004),
            0.0046,
            v,
            out,
            IRONWORK,
        )
    box, spring, lift = (116, 104, 92), shade(IRONWORK, 1.16), v + out * 0.0006
    ledge(
        m,
        (u - 0.0085, u + 0.0085),
        lift,
        0.0064,
        (r - 0.008, r + 0.006),
        out,
        box,
        (150, 136, 120),
        True,
    )
    ledge(
        m,
        (u - 0.022, u + 0.022),
        lift,
        0.0064,
        (r + 0.0115, r + 0.016),
        out,
        spring,
        shade(spring, 1.2),
    )
    on_side(
        m,
        (u - 0.011, u + 0.011),
        (r + 0.0065, r + 0.0115),
        lift + out * 0.0064,
        out,
        shade(spring, 0.9),
    )


def brake_gear(m: Model, axles: tuple[float, ...], r: float, low: float, far: float) -> None:
    """A wooden brake block at one wheel on each side, worked by a long iron lever `far` out."""
    front, back = axles[0], axles[-1]
    at = front - r - 0.005
    for out in (1.0, -1.0):
        on_side(
            m,
            (at - 0.005, at + 0.004),
            (r * 0.6, r * 1.5),
            out * (TREAD + 0.005),
            out,
            (112, 78, 50),
        )
        brace(
            m,
            (at, r * 1.05),
            (back + r * 0.7, low - 0.006),
            0.0042,
            out * far,
            out,
            BRIGHT_IRON,
        )


def drawgear(m: Model, e: Era, h: float, low: float, top: float) -> None:
    """What joins one wagon to the next: the solebars' own ends bound in iron for buffers at
    first, and later round ones on sprung rams, with a hook and a link of chain between."""
    middle = (low + top) / 2
    ring, _ = circle(8)
    for end, out in ((h, 1.0), (-h, -1.0)):
        for v in (0.046, -0.046):
            if e.dumb:
                ram = tuple(sorted((end, end + out * 0.018)))
                block(
                    m,
                    ram,
                    (v - 0.0105, v + 0.0105),
                    (low, top - 0.001),
                    TIMBER,
                    shade(TIMBER, 1.16),
                )
                flat(
                    m,
                    tuple(sorted((end + out * 0.008, end + out * 0.013))),
                    (v - 0.0105, v + 0.0105),
                    top,
                    IRONWORK,
                )
                continue
            rolled(m, (end, v, middle), ordered((0.0068, 0.0), (0.0056, out * 0.012)), (IRONWORK,), sides=6,
                   across=False)  # fmt: skip
            rim = ordered((0.0125, out * 0.012), (0.0125, out * 0.016))
            rolled(m, (end, v, middle), rim, (shade(BRIGHT_IRON, 0.8),), sides=8, across=False)
            face = end + out * 0.016
            add(
                m,
                [(face, v + 0.0125 * c, middle + 0.0125 * s) for c, s in ring[:-1]],
                BRIGHT_IRON,
                (out, 0, 0),
            )
        hook = tuple(sorted((end, end + out * 0.013)))
        block(m, hook, (-0.004, 0.004), (middle - 0.004, middle + 0.005), BRIGHT_IRON)
        on_end(
            m, end + out * 0.014, (-0.0055, 0.0055), (middle - 0.018, middle - 0.003), out, IRONWORK
        )


def ordered(
    a: tuple[float, float], b: tuple[float, float]
) -> tuple[tuple[float, float], tuple[float, float]]:
    """Two points of a profile in the order they lie along the track."""
    return (a, b) if a[1] <= b[1] else (b, a)


def planked_side(
    m: Model,
    u: tuple[float, float],
    z: tuple[float, float],
    v: float,
    out: float,
    color: RGB,
    planks: int,
    seed: int = 0,
) -> None:
    """One bay of a planked side: its boards one over another, each weathered its own way, with
    the gap under each showing dark and grime along the foot."""
    z0, z1 = z
    on_side(m, u, z, v, out, shade(color, 0.6))
    step = (z1 - z0) / planks
    for k in range(planks):
        worn = 0.9 + 0.2 * roll(seed, k, int(u[0] * 997))
        tint = shade(color, worn * (0.9 if k == 0 else 1.0))
        on_side(m, u, (z0 + step * k + 0.0014, z0 + step * (k + 1)), v + out * 0.0003, out, tint)


def planked_end(
    m: Model, end: float, out: float, z: tuple[float, float], color: RGB, planks: int, wide: float
) -> None:
    """An end of boards at `end`, as planked_side."""
    z0, z1 = z
    on_end(m, end, (-wide, wide), z, out, shade(color, 0.6))
    step = (z1 - z0) / planks
    for k in range(planks):
        tint = shade(color, 0.9 + 0.2 * roll(k, int(end * 997)))
        boards = (z0 + step * k + 0.0014, z0 + step * (k + 1))
        on_end(m, end + out * 0.0003, (-wide, wide), boards, out, tint)


def walls(
    m: Model,
    h: float,
    wide: float,
    z: tuple[float, float],
    color: RGB,
    planks: int,
    full: bool,
    bays: int = 3,
    thick: float = 0.0065,
) -> None:
    """The sides and ends of an open body: planked outside, strapped in iron between the bays,
    their edges `thick`, and inside, when it stands empty, the boards and the floor."""
    z0, z1 = z
    with m.coarse():
        m.box((-h, h), (-wide, wide), z, color)
        if not full:
            m.box(
                (-h + 0.02, h - 0.02),
                (-wide + 0.014, wide - 0.014),
                (z1 - 0.001, z1 + 0.001),
                INSIDE,
            )
    if not keeping_fine():
        return
    inner, pale = wide - thick, shade(color, 1.12)
    cuts = lengths(-h, h, 2 * h / bays + 1e-6)
    for bay, (a, b) in enumerate(cuts):
        for out in (1.0, -1.0):
            planked_side(m, (a, b), z, out * wide, out, color, planks, bay + (9 if out > 0 else 0))
            near = out * (wide + 0.001)
            for c, d in ((a, a + 0.0042), (b - 0.0042, b)):
                on_side(m, (c, d), z, near, out, IRONWORK)
            rim = tuple(sorted((out * inner, out * wide)))
            for c, d in lengths(a, b, 0.07):
                flat(m, (c, d), rim, z1, shade(pale, 0.94 + 0.12 * roll(int(c * 997))))
                if not full:
                    on_side(m, (c, d), (z0 + 0.002, z1), out * inner, -out, shade(color, 0.72))
    for end, out in ((h, 1.0), (-h, -1.0)):
        planked_end(m, end, out, z, color, planks, wide)
        for v in (wide - 0.005, -wide + 0.0005):
            on_end(m, end + out * 0.0008, (v, v + 0.0045), z, out, IRONWORK)
        lip = tuple(sorted((end, end - out * thick)))
        flat(m, lip, (-wide, wide), z1 + 0.0002, pale)
        if not full:
            on_end(
                m, end - out * thick, (-inner, inner), (z0 + 0.002, z1), -out, shade(color, 0.72)
            )
    if full:
        shade_under(m, h - thick, inner, z1 - 0.003)
    else:
        floor_boards(m, h - thick, inner, z0 + 0.002, DECK)


def floor_boards(m: Model, h: float, wide: float, z: float, color: RGB, boards: int = 5) -> None:
    """A floor of boards laid along the wagon, dark in the gaps between them."""
    for a, b in lengths(-h, h, 0.06):
        for half in ((-wide, 0.0), (0.0, wide)):
            flat(m, (a, b), half, z, shade(color, 0.6))
        for k in range(boards):
            c, d = -wide + 2 * wide * k / boards, -wide + 2 * wide * (k + 1) / boards
            flat(
                m,
                (a, b),
                (c + 0.0012, d - 0.0012),
                z + 0.0004,
                shade(color, 0.88 + 0.2 * roll(k, int(a * 997))),
            )


def shade_under(m: Model, h: float, wide: float, z: float) -> None:
    """The dark a load stands in: the floor of a full wagon."""
    for a, b in lengths(-h, h, 0.06):
        for half in ((-wide, 0.0), (0.0, wide)):
            flat(m, (a, b), half, z, shade(INSIDE, 0.8))


def deck(m: Model, e: Era, h: float, paint: RGB, full: bool) -> float:
    """A deck of boards within a low painted rail; where what stands on it stands."""
    z, wide = e.floor + 0.003, e.wide
    rail = z + 0.007
    with m.coarse():
        m.box((-h, h), (-wide, wide), (e.floor - 0.004, z), paint)
    if not keeping_fine():
        return rail
    for a, b in lengths(-h, h, 0.065):
        for out in (1.0, -1.0):
            tint = shade(paint, 1.0 + 0.1 * roll(int(a * 997), int(out)))
            ledge(
                m,
                (a, b),
                out * (wide - 0.005),
                0.005,
                (e.floor - 0.005, rail),
                out,
                tint,
                shade(tint, 1.14),
            )
    for end, out in ((h, 1.0), (-h, -1.0)):
        on_end(m, end, (-wide, wide), (e.floor - 0.005, rail), out, shade(paint, 1.04))
        flat(
            m,
            tuple(sorted((end, end - out * 0.006))),
            (-wide, wide),
            rail + 0.0002,
            shade(paint, 1.16),
        )
    if full:
        shade_under(m, h - 0.006, wide - 0.005, rail - 0.002)
    else:
        floor_boards(m, h - 0.006, wide - 0.005, z, DECK)
    for out in (1.0, -1.0):
        for k in range(4):
            u = -h + 0.02 + (2 * h - 0.04) * k / 3
            on_side(m, (u - 0.004, u + 0.004), (e.floor - 0.004, rail - 0.001), out * (wide + 0.0006), out,
                    IRONWORK)  # fmt: skip
    return rail


def side_door(
    m: Model,
    half: float,
    z: tuple[float, float],
    wide: float,
    letters: Sequence[tuple[float, float]] = (),
) -> None:
    """The ironwork of a door in each side: a hinge strap near each end, a pin, and the braces
    of the bays beside it. Straps and pins keep clear of the `letters` painted on the door, given
    as they reach along the left side, and are left off where there is no room beside them."""
    z0, z1 = z
    middle = (z0 + z1) / 2
    straps = [_beside(u, letters, 0.0032, half - 0.0042) for u in (-half * 0.55, half * 0.55)]
    pins = [u for u in (-half + 0.011, half - 0.011) if _beside(u, letters, 0.003, half) == u]
    for out in (1.0, -1.0):
        v = out * (wide + 0.0012)
        for u in (out * strap for strap in straps if strap is not None):
            on_side(m, (u - 0.0032, u + 0.0032), (z0 + 0.001, z1 - 0.002), v, out, IRONWORK)
        for lean in (1.0, -1.0):
            brace(m, (lean * (half + 0.009), z0 + 0.004), (lean * (3 * half - 0.01), z1 - 0.004), 0.0046, v,
                  out, IRONWORK)  # fmt: skip
        for u in (out * pin for pin in pins):
            on_side(
                m, (u - 0.003, u + 0.003), (middle - 0.002, middle + 0.002), v, out, BRIGHT_IRON
            )


def _beside(
    u: float, letters: Sequence[tuple[float, float]], half: float, end: float
) -> float | None:
    """The place nearest to `u` and within `end` of the middle where a strap reaching `half` to
    each side stands a pixel clear of all the `letters`, if there is one."""
    room = half + DOT[0]
    places = [u, *(a - room for a, _ in letters), *(b + room for _, b in letters)]
    clear = [
        place
        for place in places
        if abs(place) + half <= end + 1e-9
        and all(place <= a - room + 1e-9 or place >= b + room - 1e-9 for a, b in letters)
    ]
    return min(clear, key=lambda place: abs(place - u), default=None)


# Letters -----------------------------------------------------------------------------------------

DIGITS = {
    "0": ("XXX", "X.X", "X.X", "X.X", "XXX"),
    "1": (".X.", "XX.", ".X.", ".X.", "XXX"),
    "2": ("XXX", "..X", "XXX", "X..", "XXX"),
    "3": ("XXX", "..X", ".XX", "..X", "XXX"),
    "4": ("X.X", "X.X", "XXX", "..X", "..X"),
    "5": ("XXX", "X..", "XXX", "..X", "XXX"),
    "6": ("XXX", "X..", "XXX", "X.X", "XXX"),
    "7": ("XXX", "..X", ".X.", ".X.", ".X."),
    "8": ("XXX", "X.X", "XXX", "X.X", "XXX"),
    "9": ("XXX", "X.X", "XXX", "..X", "XXX"),
    "L": ("X..", "X..", "X..", "X..", "XXX"),
    "P": ("XXX", "X.X", "XXX", "X..", "X.."),
    "W": ("X.X", "X.X", "XXX", "XXX", "X.X"),
    "&": (".X.", "X.X", ".X.", "X.X", ".XX"),
}
# How far apart the dots of the letters painted on a wagon are, along it and up it: a pixel of the
# closest zoom on a sharp screen; and how wide and tall a dot is painted, short of that pixel, as
# the painter takes in all the finer ones its edges lie on.
DOT = (0.0048225309, 0.0055685790)
PEN = (0.75 * DOT[0], 0.75 * DOT[1])
# How many pixels of that zoom further down a picture what stands a cell nearer the viewer lies.
NEARER = 103.68


def on_dots(x: float, z: float, v: float) -> tuple[float, float]:
    """Where to paint a dot so it fills one pixel and no other when the car is seen straight from
    the side: the spot on a side `v` out nearest to `x` along it and `z` up."""
    along, up = x / DOT[0], z / DOT[1] - abs(v) * NEARER
    return x + (round(along) + 0.1 - along) * DOT[0], z + (round(up) + 0.1 - up) * DOT[1]


def number(m: Model, text: str, middle: tuple[float, float], v: float, color: RGB = CHALK) -> None:
    """A few small figures painted on both sides `v` out round `middle`, (u, z), reading from the
    back on the left side and from the front on the right; seen only at the closest zoom, each
    stroke a line a pixel thick."""
    (u, z), (wide, high) = middle, DOT
    columns = 4 * len(text) - 2
    with m.finest():
        for out in (1.0, -1.0):
            start, foot = on_dots(out * u - columns / 2 * wide, z - 2 * high, v)
            for k, letter in enumerate(text):
                for r, row in enumerate(DIGITS[letter]):
                    for run in runs(row):
                        a, b = (start + (4 * k + c) * wide for c in run)
                        span = (a, b + PEN[0]) if out > 0 else (-b - PEN[0], -a)
                        low = foot + (4 - r) * high
                        on_side(m, span, (low, low + PEN[1]), out * v, out, color)


def runs(row: str) -> list[tuple[int, int]]:
    """Where the strokes in a row of dots start and end."""
    found = []
    for k, mark in enumerate(row):
        if mark == "X":
            if k and row[k - 1] == "X":
                found[-1] = (found[-1][0], k)
            else:
                found.append((k, k))
    return found


def painted(m: Model, patches: list[Patch], wide: float, lift: float = 0.0006) -> None:
    """Patches on both sides of a body `wide` out, the later over the earlier."""
    for k, (a, b, c, d, color) in enumerate(patches):
        for out in (1.0, -1.0):
            on_side(m, (a, b), (c, d), out * (wide + lift + 0.00012 * min(k, 20)), out, color)


def canvas_roof(
    m: Model, h: float, wide: float, top: float, rise: float, color: RGB, seams: float
) -> None:
    """An arched roof of canvas, its seams across it, a gutter along each eave and soot in the
    middle of it."""
    half, arc = wide + 0.0045, 7
    cuts: list[tuple[float, bool]] = [(-h - 0.005, False), (-h + 0.004, False)]
    inner = lengths(-h + 0.004, h - 0.004, seams)
    for k, (_, b) in enumerate(inner):
        if k + 1 < len(inner):
            cuts += [(b - 0.0022, False), (b + 0.0022, True)]
    cuts += [(h - 0.004, False), (h + 0.005, False)]
    sections = []
    for k, (u, _) in enumerate(cuts):
        less = 0.82 if k in (0, len(cuts) - 1) else 1.0
        sections.append(
            (
                u,
                [
                    (
                        half * math.cos(math.pi * j / arc),
                        top + rise * less * math.sin(math.pi * j / arc),
                    )
                    for j in range(arc + 1)
                ],
            )
        )

    def paint(i: int, j: int) -> RGB:
        if cuts[i + 1][1]:
            return shade(color, 0.74)
        soot = 0.9 if j in (3,) else 1.0
        return shade(color, soot * (0.96 + 0.08 * roll(i, j)))

    skin(m, sections, paint)
    for a, b in lengths(-h - 0.004, h + 0.004, 0.06):
        for out in (1.0, -1.0):
            eave = tuple(sorted((out * half, out * (half + 0.0016))))
            block(
                m, (a, b), eave, (top - 0.004, top + 0.0012), shade(color, 0.56), shade(color, 0.8)
            )


def oil_lamp(m: Model, u: float, high: float, color: RGB = (92, 90, 90)) -> None:
    """An oil lamp let into the roof, its chimney capped."""
    profile = (
        (0.0095, 0.0),
        (0.0085, 0.007),
        (0.0052, 0.0085),
        (0.0052, 0.013),
        (0.0078, 0.0135),
        (0.0062, 0.0175),
    )
    shades = (color, shade(color, 1.1), shade(color, 0.8), shade(color, 1.2), color)
    turned(m, (u, 0.0, high - 0.003), profile, shades, sides=7, top=shade(color, 1.3))


def luggage_rails(m: Model, span: tuple[float, float], wide: float, z: float) -> None:
    """Low iron rails round a place for luggage on a roof."""
    u0, u1 = span
    for a, b in lengths(u0, u1, 0.06):
        for v in (wide, -wide):
            block(m, (a, b), (v - 0.0016, v + 0.0016), (z + 0.0085, z + 0.0115), BRIGHT_IRON)
    for u in (u0, u1):
        block(m, (u - 0.0016, u + 0.0016), (-wide, wide), (z + 0.0085, z + 0.0115), BRIGHT_IRON)
    for a, _ in [*lengths(u0, u1, 0.045), (u1, 0.0)]:
        for v in (wide, -wide):
            block(m, (a - 0.0017, a + 0.0017), (v - 0.0017, v + 0.0017), (z, z + 0.0085), IRONWORK)


def glazed(
    m: Model,
    at: float,
    half: float,
    z: tuple[float, float],
    wide: float,
    frame: RGB,
    glass: RGB,
    lift: float,
) -> None:
    """A window in both sides: its frame, the glass and a glint across its corner."""
    z0, z1 = z
    painted(
        m,
        [
            (at - half - 0.0044, at + half + 0.0044, z0 - 0.0044, z1 + 0.0044, frame),
            (at - half, at + half, z0, z1, glass),
            (at - half, at - half + 0.0044, z1 - 0.0115, z1, shade(glass, 1.7)),
        ],
        wide,
        lift,
    )
