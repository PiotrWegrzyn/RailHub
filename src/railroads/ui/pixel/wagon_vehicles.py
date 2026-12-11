"""The vehicles wagons carry (railroads.ui.pixel.wagons), each as it was built when the wagon was:
motor cars from the upright ones of 1915 to today's, on one deck or up to three, tanks chained
down to a flat wagon, and planes in parts, a fuselage in its cradles, engines on their stands and
wings on edge in a frame.

Sizes are in model cells, as in railroads.ui.pixel.trains: u along the track, v across it, z up
from the rails.
"""

import itertools
import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace

from railroads.sim.goods import Good
from railroads.ui.pixel.models import RGB, Model, Vec3, keeping_fine, shade
from railroads.ui.pixel.wagon_bodies import (
    BRASS,
    PEN,
    lengths,
    painted,
)
from railroads.ui.pixel.wagon_eras import Era
from railroads.ui.pixel.wagon_shapes import (
    FLAT,
    add,
    block,
    brace,
    circle,
    flat,
    ledge,
    on_end,
    on_side,
    pick,
    roll,
    rolled,
    skin,
    turned,
)

VEHICLES = frozenset({Good.CARS, Good.TANKS, Good.PLANES})

TYRE: RGB = (48, 46, 48)
PANE: RGB = (150, 182, 204)
VINTAGE: tuple[RGB, ...] = (
    (198, 54, 48),
    (64, 104, 176),
    (238, 208, 138),
    (66, 128, 84),
    (146, 70, 110),
)


def grown(m: Model, start: int, at: tuple[float, float], size: float) -> None:
    """Makes what was built since `start` `size` times as big, standing where it stands: `at` its
    middle along the wagon and the floor under it."""
    u, z = at
    m.faces[start:] = [
        replace(
            face,
            corners=[
                (u + (a - u) * size, b * size, z + (c - z) * size) for a, b, c in face.corners
            ],
        )
        for face in m.faces[start:]
    ]


def road_wheel(
    m: Model, u: float, v: float, z: float, r: float, hub: RGB, out: float, share: float = 0.62
) -> None:
    """A motor car's wheel: a black tyre and its `hub` in another colour, on the side that shows."""
    ring, _ = circle(10)
    rolled(m, (u, v, z), ((r, -0.0026), (r, 0.0026)), (TYRE,), sides=10)
    for part, lift, tint in (
        (1.0, 0.0026, TYRE),
        (share, 0.003, hub),
        (0.2, 0.0034, shade(hub, 0.6)),
    ):
        face: list[Vec3] = [
            (u + r * part * c, v + out * lift, z + r * part * s) for c, s in ring[:-1]
        ]
        add(m, face, tint, (0, out, 0))


def vintage(m: Model, u: float, z: float, ahead: float, color: RGB) -> None:
    """A motor car of about 1915 standing on `z` with its middle at `u` and its front the way
    `ahead` says: a high closed body behind a narrow bonnet and a brass radiator, black wings
    over yellow wheels."""

    def span(a: float, b: float) -> tuple[float, float]:
        low, high = sorted((u + ahead * a, u + ahead * b))
        return low, high

    black, wide = (62, 58, 62), 0.027
    block(m, span(-0.06, 0.062), (-0.02, 0.02), (z + 0.0105, z + 0.0165), black)
    for a in (0.0475, -0.044):
        for side in (1.0, -1.0):
            road_wheel(m, u + ahead * a, side * 0.0295, z + 0.0146, 0.0146, (246, 206, 96), side)
    block(m, span(-0.061, 0.018), (-wide, wide), (z + 0.0165, z + 0.0375), color, shade(color, 1.1))
    block(
        m,
        span(0.018, 0.0585),
        (-0.0165, 0.0165),
        (z + 0.0165, z + 0.0355),
        shade(color, 1.06),
        shade(color, 1.24),
    )
    block(
        m, span(0.0585, 0.0625), (-0.0155, 0.0155), (z + 0.0135, z + 0.038), BRASS, (250, 214, 120)
    )
    block(m, span(-0.0585, 0.016), (-0.0245, 0.0245), (z + 0.0375, z + 0.0565), color)
    for side in (1.0, -1.0):
        near = side * (wide + 0.0003)
        on_side(m, span(-0.061, 0.018), (z + 0.0362, z + 0.0378), near, side, shade(color, 1.5))
        on_side(m, span(-0.0205, -0.0185), (z + 0.0175, z + 0.0365), near, side, shade(color, 0.6))
        for a, b in ((-0.0535, -0.0235), (-0.0165, 0.0115)):
            on_side(m, span(a, b), (z + 0.041, z + 0.0535), side * 0.0249, side, PANE)
        for k in range(3):
            c = 0.027 + 0.0098 * k
            on_side(
                m,
                span(c, c + 0.0005),
                (z + 0.0215, z + 0.031),
                side * 0.0168,
                side,
                shade(color, 0.62),
            )
        for a, b in ((0.029, 0.0655), (-0.064, -0.0265)):
            low, high = sorted((side * 0.0205, side * 0.034))
            block(m, span(a, b), (low, high), (z + 0.0282, z + 0.0312), black, (104, 98, 104))
        low, high = sorted((side * 0.0205, side * 0.0325))
        block(
            m, span(-0.0265, 0.029), (low, high), (z + 0.0105, z + 0.0132), black, (124, 116, 112)
        )
        lamp = sorted((side * 0.0155, side * 0.024))
        block(
            m,
            span(0.0605, 0.066),
            (lamp[0], lamp[1]),
            (z + 0.0265, z + 0.0355),
            BRASS,
            (250, 214, 120),
        )
    for end, out in ((0.0163, ahead), (-0.0588, -ahead)):
        on_end(m, u + ahead * end, (-0.0205, 0.0205), (z + 0.0405, z + 0.0535), out, PANE)
    block(
        m, span(-0.0625, 0.0225), (-0.0275, 0.0275), (z + 0.0565, z + 0.061), black, (112, 106, 112)
    )


# Later motor cars -----------------------------------------------------------------------------


@dataclass(frozen=True)
class Motor:
    """How the motor cars of an age are drawn: their side from above the sills, (u, z) points from
    the tail's foot round to the nose's, the cabin on it, its panes as from where to where along
    it, the wheels' middles and size, and whether the roof is another colour."""

    body: tuple[tuple[float, float], ...]
    cabin: tuple[tuple[float, float], ...]
    panes: tuple[tuple[float, float], ...]
    glass: tuple[float, float]
    axles: tuple[float, float]
    wheel: float
    wings: bool = False
    two_tone: bool = False


MOTORS: dict[int, Motor] = {
    5: Motor(
        body=((-0.083, 0.011), (-0.084, 0.022), (-0.074, 0.032), (-0.05, 0.0355), (0.03, 0.0355), (0.072, 0.033), (0.082, 0.026), (0.084, 0.011)),
        cabin=((-0.064, 0.0345), (-0.047, 0.0495), (-0.024, 0.0545), (0.01, 0.0535), (0.03, 0.0345)),
        panes=((-0.047, -0.0185), (-0.0125, 0.0135)),
        glass=(0.0385, 0.0485),
        axles=(0.053, -0.052),
        wheel=0.0132,
        wings=True,
    ),
    6: Motor(
        body=((-0.088, 0.011), (-0.09, 0.029), (-0.05, 0.0305), (0.034, 0.0305), (0.084, 0.0285), (0.087, 0.011)),
        cabin=((-0.052, 0.0295), (-0.036, 0.0465), (0.004, 0.0465), (0.026, 0.0295)),
        panes=((-0.037, -0.018), (-0.012, 0.0095)),
        glass=(0.0335, 0.0425),
        axles=(0.054, -0.053),
        wheel=0.0122,
        two_tone=True,
    ),
    7: Motor(
        body=((-0.08, 0.011), (-0.082, 0.029), (-0.06, 0.0335), (0.036, 0.0315), (0.076, 0.025), (0.082, 0.011)),
        cabin=((-0.077, 0.0325), (-0.064, 0.049), (-0.012, 0.0525), (0.01, 0.0485), (0.042, 0.031)),
        panes=((-0.058, -0.0245), (-0.0185, 0.0125)),
        glass=(0.0355, 0.0465),
        axles=(0.052, -0.05),
        wheel=0.0138,
    ),
}  # fmt: skip
PAINTS: tuple[RGB, ...] = (
    (206, 54, 50), (236, 222, 180), (70, 116, 188), (228, 160, 54), (84, 148, 104), (226, 230, 232), (146, 66, 118), (72, 74, 84),
)  # fmt: skip


def motor(
    m: Model, u: float, z: float, ahead: float, color: RGB, age: int, size: float = 1.0
) -> None:
    """A motor car of an age of wagons standing on `z` with its middle at `u`, its front the way
    `ahead` says."""
    how = MOTORS[age]
    start = len(m.faces)

    def at(a: float) -> float:
        return u + ahead * a

    def span(a: float, b: float) -> tuple[float, float]:
        low, high = sorted((at(a), at(b)))
        return low, high

    wide, inner = 0.035, 0.0305
    _extruded(m, [(at(a), z + b) for a, b in how.body], wide, color, shade(color, 1.16))
    roof = (244, 240, 228) if how.two_tone else shade(color, 1.16)
    _extruded(m, [(at(a), z + b) for a, b in how.cabin], inner, color, roof)
    tail, nose = how.body[0][0], how.body[-1][0]
    for side in (1.0, -1.0):
        for a, b in how.panes:
            on_side(
                m,
                span(a, b),
                (z + how.glass[0], z + how.glass[1]),
                side * (inner + 0.0004),
                side,
                PANE,
            )
        near = side * (wide + 0.0004)
        on_side(
            m,
            span(-0.0155, -0.0155 + PEN[0]),
            (z + 0.014, z + how.glass[0] - 0.005),
            near,
            side,
            shade(color, 0.56),
        )
        on_side(
            m,
            span(tail + 0.008, nose - 0.008),
            (z + 0.0225, z + 0.0229),
            near,
            side,
            (236, 236, 238) if age != 7 else shade(color, 1.4),
        )
        on_side(
            m, span(tail + 0.006, nose - 0.006), (z + 0.0105, z + 0.0135), near, side, (58, 56, 60)
        )
        for a in how.axles:
            if how.wings:
                arch = tuple(sorted((side * (wide - 0.001), side * (wide + 0.0034))))
                block(
                    m,
                    span(a - 0.021, a + 0.021),
                    arch,
                    (z + 0.0175, z + 0.0285),
                    shade(color, 0.94),
                    shade(color, 1.22),
                )
            road_wheel(
                m,
                at(a),
                side * (wide - 0.0005 + (0.0024 if how.wings else 0.0)),
                z + how.wheel,
                how.wheel,
                (214, 216, 220),
                side,
                0.56,
            )
    lamps = (z + 0.0185, z + 0.0245)
    for end, out, tint in ((nose, ahead, (255, 240, 196)), (tail, -ahead, (226, 52, 44))):
        face = u + ahead * end + out * 0.0008
        on_end(m, face, (-0.02, 0.02), (z + 0.0125, z + 0.0175), out, (214, 216, 220))
        for v in (-0.029, 0.021):
            on_end(m, face, (v, v + 0.008), lamps, out, tint)
    glass = how.cabin[-2], how.cabin[-1]
    for (a0, b0), (a1, b1) in (glass, (how.cabin[1], how.cabin[0])):
        screen: list[Vec3] = []
        for share, v in (
            (0.12, -inner + 0.004),
            (0.12, inner - 0.004),
            (0.82, inner - 0.003),
            (0.82, -inner + 0.003),
        ):
            screen.append((at(a0 + (a1 - a0) * share), v, z + b0 + (b1 - b0) * share + 0.0012))
        way = 1.0 if a1 > a0 else -1.0
        tilt = math.hypot(a1 - a0, b1 - b0)
        add(m, screen, PANE, (ahead * way * (b0 - b1) / tilt, 0.0, abs(a1 - a0) / tilt))
    if size != 1.0:
        grown(m, start, (u, z), size)


def _extruded(
    m: Model, outline: Sequence[tuple[float, float]], wide: float, color: RGB, top: RGB
) -> None:
    """A shape stood across the wagon: both its sides, and the edges over it."""
    middle = sum(u for u, _ in outline) / len(outline)
    for out in (1.0, -1.0):
        add(m, [(u, out * wide, z) for u, z in outline], color, (0, out, 0))
    for (au, az), (bu, bz) in itertools.pairwise(outline):
        size = math.hypot(bu - au, bz - az)
        nu, nz = (bz - az) / size, (bu - au) / size
        if nz < 0 or (abs(nz) < 1e-9 and nu * (au - middle) < 0):
            nu, nz = -nu, -nz
        elif nz > 0:
            nu = -nu
        parts = max(1, round(size / 0.05))
        for k in range(parts):
            (cu, cz), (du, dz) = (
                (au + (bu - au) * n / parts, az + (bz - az) * n / parts) for n in (k, k + 1)
            )
            for low, high in ((-wide, 0.0), (0.0, wide)) if nz > 0.4 else ((-wide, wide),):
                edge: list[Vec3] = [(cu, low, cz), (du, low, dz), (du, high, dz), (cu, high, cz)]
                add(m, edge, top if nz > 0.4 else shade(color, 0.96), (nu, 0.0, nz))


# How many motor cars stand on each deck of a wagon of an age, from the lowest, how far apart the
# decks are, and how big the cars are drawn.
DECKS: dict[int, tuple[tuple[int, ...], float, float]] = {
    5: ((3, 2), 0.071, 1.12),
    6: ((4, 4), 0.066, 1.08),
    7: ((5, 4, 4), 0.0605, 1.06),
}


def _motor_rack(m: Model, full: bool, e: Era) -> None:
    """A wagon for motor cars with a deck over a deck on posts, the upper ones reached by a ramp:
    cars in many colours nose to tail on a loaded one."""
    h, wide = e.half, e.wide
    counts, gap, size = DECKS[e.generation]
    paint = {5: (96, 104, 112), 6: (170, 74, 48), 7: (196, 200, 204)}[e.generation]
    z = e.floor + 0.004
    top = z + gap * (len(counts) - 1) + 0.028
    with m.coarse():
        for k in range(len(counts)):
            m.box((-h, h), (-wide, wide), (z + gap * k - 0.006, z + gap * k), paint)
        for u in (-h + 0.005, 0.0, h - 0.005):
            for v in (-wide + 0.004, wide - 0.004):
                m.box((u - 0.005, u + 0.005), (v - 0.004, v + 0.004), (z, top), paint)
    number = 0
    for k, count in enumerate(counts):
        deck = z + gap * k
        if keeping_fine():
            _deck(m, h - (0.0 if k == 0 else 0.004), wide, deck, paint, k > 0)
        step = (2 * h - 0.012) / max(counts)
        for n in range(count if full else 0):
            u = (n - (count - 1) / 2) * step
            color = PAINTS[(number * 3 + k) % len(PAINTS)]
            number += 1
            with m.coarse():
                m.box((u - 0.078, u + 0.078), (-0.036, 0.036), (deck + 0.008, deck + 0.036), color)
                m.box(
                    (u - 0.05, u + 0.022),
                    (-0.032, 0.032),
                    (deck + 0.036, deck + 0.054),
                    shade(color, 0.7),
                )
            if keeping_fine():
                start = len(m.faces)
                motor(m, u, deck, 1.0, color, e.generation, size)
                if k + 1 < len(counts):
                    _under_a_deck(m, start, deck + 0.04 * size)
    if not keeping_fine():
        return
    posts = 2 * max(counts) - (1 if e.generation != 5 else 0)
    light = shade(paint, 1.3)
    for n in range(posts):
        u = -h + 0.004 + (2 * h - 0.008) * n / (posts - 1)
        for side in (1.0, -1.0):
            v = side * (wide - 0.0032)
            for a, b in lengths(z - 0.002, top, gap):
                block(
                    m,
                    (u - 0.0024, u + 0.0024),
                    tuple(sorted((v, v + side * 0.003))),
                    (a, b),
                    paint,
                    light,
                )
    for side in (1.0, -1.0):
        for a, b in lengths(-h + 0.004, h - 0.004, 0.06):
            on_side(m, (a, b), (top - 0.0075, top - 0.0035), side * (wide - 0.0004), side, light)


def _under_a_deck(m: Model, start: int, high: float) -> None:
    """Leaves out the roofs built since `start` over `high`, hidden by the deck over them."""
    m.faces[start:] = [
        face
        for face in m.faces[start:]
        if face.normal[2] < 0.4 or min(z for _, _, z in face.corners) < high
    ]


def _deck(m: Model, h: float, wide: float, z: float, paint: RGB, raised: bool) -> None:
    """A deck of ribbed steel with a lip along its sides."""
    for k, (a, b) in enumerate(lengths(-h, h, 0.04)):
        tint = shade((104, 102, 102), 0.9 + 0.16 * roll(k, int(z * 99)))
        for side in ((-wide + 0.004, 0.0), (0.0, wide - 0.004)):
            flat(m, (a, b), side, z, tint)
    for a, b in lengths(-h, h, 0.06):
        for out in (1.0, -1.0):
            ledge(
                m,
                (a, b),
                out * (wide - 0.004),
                0.004,
                (z - 0.0075, z + 0.003),
                out,
                paint,
                shade(paint, 1.3),
            )
    for end, out in ((h, 1.0), (-h, -1.0)):
        on_end(
            m,
            end,
            (-wide, wide),
            (z - 0.0075, z + (0.003 if raised else 0.001)),
            out,
            shade(paint, 0.9),
        )


# Tanks ----------------------------------------------------------------------------------------

OLIVE: dict[int, RGB] = {5: (112, 120, 74), 6: (96, 112, 70), 7: (106, 118, 84)}


def _tank_flat(m: Model, full: bool, e: Era) -> None:
    """A heavy flat wagon with chains along it, and on a loaded one a tank of its age lashed down,
    or from 1972 two of them."""
    h, wide = e.half, e.wide
    z = e.floor + 0.004
    with m.coarse():
        m.box((-h, h), (-wide, wide), (z - 0.01, z), (92, 90, 88))
    if keeping_fine():
        _deck(m, h, wide, z, (96, 100, 84), False)
        for u in (-h * 0.94, -h * 0.5, 0.0, h * 0.5, h * 0.94):
            for side in (1.0, -1.0):
                v = side * (wide - 0.009)
                block(
                    m,
                    (u - 0.004, u + 0.004),
                    (v - 0.003, v + 0.003),
                    (z, z + 0.0065),
                    (206, 168, 60),
                )
    if not full:
        return
    count = 2 if e.generation == 7 else 1
    for k in range(count):
        u = (k - (count - 1) / 2) * h * 0.98
        color = OLIVE[e.generation]
        with m.coarse():
            m.box((u - 0.16, u + 0.16), (-0.08, 0.08), (z, z + 0.058), color)
            m.box((u - 0.062, u + 0.05), (-0.055, 0.055), (z + 0.058, z + 0.094), shade(color, 1.1))
            m.box((u + 0.05, u + 0.18), (-0.007, 0.007), (z + 0.068, z + 0.08), shade(color, 0.8))
        if keeping_fine():
            start = len(m.faces)
            armour(m, u, z, color, e.generation)
            grown(m, start, (u, z), 1.36)


def armour(m: Model, u: float, z: float, color: RGB, age: int) -> None:
    """A tank: its tracks over a row of road wheels, a sloping hull, a turret, round and cast at
    first and later built of flat plates, a long gun, hatches, stowed boxes and tow ropes."""
    dark, light = shade(color, 0.66), shade(color, 1.2)
    track = [
        (-0.118, 0.016),
        (-0.1, 0.0),
        (0.094, 0.0),
        (0.12, 0.017),
        (0.112, 0.0285),
        (-0.112, 0.0285),
    ]
    for side in (1.0, -1.0):
        low, high = sorted((side * 0.034, side * 0.0585))
        for out, at in ((1.0, high), (-1.0, low)):
            add(m, [(u + a, at, z + b) for a, b in track], (62, 58, 54), (0, out, 0))
        for (a0, b0), (a1, b1) in itertools.pairwise([*track[2:], track[0]]):
            size = math.hypot(a1 - a0, b1 - b0)
            nu, nz = (b1 - b0) / size, -(a1 - a0) / size
            if abs(nz) > 0.95:
                continue
            for p in range(3):
                c0, c1 = a0 + (a1 - a0) * p / 3, a0 + (a1 - a0) * (p + 1) / 3
                d0, d1 = b0 + (b1 - b0) * p / 3, b0 + (b1 - b0) * (p + 1) / 3
                tread: list[Vec3] = [
                    (u + c0, low, z + d0),
                    (u + c0, high, z + d0),
                    (u + c1, high, z + d1),
                    (u + c1, low, z + d1),
                ]
                add(m, tread, (84, 78, 72) if p % 2 else (64, 60, 56), (nu, 0.0, nz))
        count = {5: 6, 6: 5, 7: 7}[age]
        reach = 0.0885
        for n in range(count):
            at_ = u - reach + 2 * reach * n / (count - 1)
            ring, _ = circle(9)
            r = min(0.0132, reach / count * 0.92)
            for share, lift, tint in (
                (1.0, 0.0006, (46, 44, 42)),
                (0.74, 0.001, color),
                (0.28, 0.0014, light),
            ):
                disc: list[Vec3] = [
                    (at_ + r * share * c, side * (0.0585 + lift), z + 0.0135 + r * share * s)
                    for c, s in ring[:-1]
                ]
                add(m, disc, tint, (0, side, 0))
        if age == 7:
            for a, b in lengths(u - 0.108, u + 0.1, 0.035):
                on_side(
                    m,
                    (a, b - 0.0012),
                    (z + 0.0185, z + 0.032),
                    side * 0.061,
                    side,
                    shade(color, 1.05),
                )
        for a, b in lengths(u - 0.113, u + 0.106, 0.045):
            ledge(m, (a, b), side * 0.034, 0.026, (z + 0.0285, z + 0.0325), side, color, light)
    hull = [(-0.116, 0.03), (-0.114, 0.0425), (0.062, 0.0425), (0.112, 0.0285)]
    _extruded(m, [(u + a, z + b) for a, b in hull], 0.047, color, light)
    for side in (1.0, -1.0):
        for a, b, tall in ((-0.1, -0.062, 0.0095), (-0.054, -0.028, 0.007)):
            low, high = sorted((side * 0.047, side * 0.0585))
            block(
                m,
                (u + a, u + b),
                (low, high),
                (z + 0.0325, z + 0.0325 + tall),
                dark,
                shade(color, 1.05),
            )
    for k in range(4):
        at_ = u - 0.106 + 0.0105 * k
        flat(m, (at_, at_ + 0.0052), (-0.03, 0.03), z + 0.0429, dark)
    at_, base = u - 0.006, z + 0.0425
    if age < 7:
        tall = 0.0265 if age == 5 else 0.0225
        turned(m, (at_, 0.0, base), ((0.036, 0.0), (0.041, tall * 0.4), (0.0355, tall * 0.8), (0.023, tall)),
               (dark, color, light), sides=12, top=shade(color, 1.26), tints=(1.0, 0.95, 1.05))  # fmt: skip
        turned(
            m,
            (at_ - 0.014, 0.011, base + tall - 0.001),
            ((0.0115, 0.0), (0.0115, 0.006)),
            (color,),
            sides=8,
            top=dark,
        )
    else:
        tall = 0.023
        shape = [(-0.056, 0.004), (-0.054, 0.021), (0.02, 0.023), (0.05, 0.011), (0.044, 0.002)]
        _extruded(m, [(at_ + a, base + b) for a, b in shape], 0.0405, color, light)
        for v in (-0.018, 0.016):
            turned(
                m,
                (at_ - 0.012, v, base + tall - 0.0015),
                ((0.0095, 0.0), (0.0095, 0.0045)),
                (color,),
                sides=8,
                top=dark,
            )
    gun = base + tall * 0.5
    reach = {5: 0.104, 6: 0.128, 7: 0.14}[age]
    start_ = at_ + (0.034 if age < 7 else 0.044)
    rolled(m, (start_, 0.0, gun), ((0.0086, 0.0), (0.0086, 0.011), (0.0046, 0.013), (0.0046, reach * 0.55), (0.0062, reach * 0.56), (0.0062, reach * 0.68), (0.0044, reach * 0.69), (0.0044, reach)),
           (dark, dark, color, color, shade(color, 0.86), color, color), sides=7, ends=(40, 38, 36), across=False)  # fmt: skip
    if age == 5:
        for side in (1.0, -1.0):
            _star(m, (u - 0.084, z + 0.0372), 0.0046, side * 0.0475, side)
    for k in range(5 if age == 7 else 0):
        blot = u - 0.09 + 0.04 * k
        flat(
            m,
            (blot, blot + 0.022),
            (-0.04 + 0.016 * (k % 3), -0.012 + 0.018 * (k % 3)),
            z + 0.0431,
            pick(((74, 70, 58), (136, 124, 88)), k),
        )
    for side in (1.0, -1.0):
        for a in (-0.112, 0.104):
            chain = side * 0.0605
            brace(
                m,
                (u + a, z + 0.024),
                (u + a * 1.2, z + 0.004),
                0.0024,
                chain,
                side,
                (206, 200, 190),
            )


def _star(m: Model, at: tuple[float, float], size: float, v: float, out: float) -> None:
    """A white star on a side."""
    u, z = at
    points: list[Vec3] = []
    for k in range(10):
        r = size if k % 2 == 0 else size * 0.45
        turn = math.pi / 2 + math.pi * k / 5
        points.append((u + r * math.cos(turn), v, z + r * math.sin(turn)))
    add(m, points, (240, 238, 228), (0, out, 0))


# Planes ---------------------------------------------------------------------------------------

SILVER: RGB = (206, 212, 220)
STAND: RGB = (222, 176, 50)


def _plane_flat(m: Model, full: bool, e: Era, part: str) -> None:
    """A long flat wagon for parts of planes, yellow stands along it: a fuselage, engines or a pair
    of wings on a loaded one."""
    h, wide = e.half, e.wide
    z = e.floor + 0.004
    with m.coarse():
        m.box((-h, h), (-wide, wide), (z - 0.01, z), (104, 106, 108))
    if keeping_fine():
        _deck(m, h, wide, z, (112, 122, 136), False)
        if not full:
            for u in (-h * 0.55, h * 0.55):
                _cradle(m, u, z, 0.05, 0.03)
    if full:
        PLANE_LOADS[part](m, e, h, wide, z)


def _cradle(m: Model, u: float, z: float, half: float, high: float) -> None:
    """A yellow stand: a beam across the deck and two arms."""
    block(
        m,
        (u - 0.005, u + 0.005),
        (-half - 0.012, half + 0.012),
        (z, z + 0.008),
        STAND,
        shade(STAND, 1.2),
    )
    for side in (1.0, -1.0):
        v = side * (half + 0.004)
        block(
            m,
            (u - 0.005, u + 0.005),
            (v - 0.0042, v + 0.0042),
            (z + 0.008, z + high),
            STAND,
            shade(STAND, 1.2),
        )


def _tube(
    m: Model,
    stations: Sequence[tuple[float, float, float]],
    middle: float,
    paint: Callable[[int, int], RGB],
) -> None:
    """A body round the line along the wagon at height `middle`: at each station along it, how wide
    and how far up it is there, flat on both sides, painted by stretch and side."""
    turns = [-70, -FLAT, FLAT, 52, 78, 102, 128, 180 - FLAT, 180 + FLAT, 250]
    ring = [(math.cos(math.radians(a)), math.sin(math.radians(a))) for a in turns]
    sections = [(u, [(r * c, middle + up + r * s) for c, s in ring]) for u, r, up in stations]
    skin(m, sections, paint)


def _fuselage(m: Model, e: Era, h: float, wide: float, z: float) -> None:
    """A plane's body in two cradles: polished metal with a red line along it in the age of
    propellers, then white over a blue line, its cut end under a yellow cover."""
    jet = e.generation >= 6
    r = 0.053 if not jet else 0.058
    middle, back, nose = z + 0.016 + r, -h + 0.02, h - 0.014
    line = (204, 58, 50) if not jet else (40, 84, 168)
    upper = SILVER if not jet else (244, 246, 248)
    with m.coarse():
        m.box((back, nose - 0.05), (-r, r), (z + 0.016, middle + r * 0.7), upper)
        m.box(
            (nose - 0.06, nose - 0.01),
            (-r * 0.6, r * 0.6),
            (middle - r * 0.5, middle + r * 0.3),
            shade(upper, 0.94),
        )
        m.box((back, nose - 0.06), (-r - 0.001, r + 0.001), (middle - 0.004, middle + 0.006), line)
        m.box((back - 0.004, back + 0.008), (-r, r), (z + 0.016, middle + r * 0.7), STAND)
    if not keeping_fine():
        return
    for u in (-h * 0.56, h * 0.4):
        _cradle(m, u, z, r * 0.8, 0.034)
    body = lengths(back + 0.012, nose - 0.105, 0.085)
    stations = [(back, r * 0.98, 0.0), *[(a, r, 0.0) for a, _ in body], (nose - 0.105, r, 0.0), (nose - 0.06, r * 0.86, -0.003),
                (nose - 0.028, r * 0.6, -0.009), (nose - 0.006, r * 0.26, -0.015), (nose, 0.004, -0.016)]  # fmt: skip
    last = len(stations) - 2

    def paint(i: int, j: int) -> RGB:
        if i == 0:
            return STAND if j % 2 else shade(STAND, 0.9)
        if i >= last - 1:
            return (74, 78, 86) if jet else SILVER
        if j in (0, 8):
            return shade(SILVER, 0.82)
        return shade(upper, 1.0 - 0.05 * (i % 2))

    _tube(m, stations, middle, paint)
    flank = r * math.cos(math.radians(FLAT))
    for a, b in body:
        painted(
            m,
            [
                (a, b, middle - 0.011, middle - 0.0045, line),
                (a, a + PEN[0], middle - 0.02, middle + 0.02, shade(upper, 0.86)),
            ],
            flank,
            0.0006,
        )
        count = 4 if jet else 3
        for n in range(count):
            u = a + (b - a) * (n + 0.5) / count
            painted(
                m,
                [(u - 0.004, u + 0.003, middle + 0.002, middle + 0.0105, (60, 78, 104))],
                flank,
                0.0014,
            )
    for side in (1.0, -1.0):
        for k in range(2):
            c = nose - 0.072 + 0.018 * k
            pane: list[Vec3] = [
                (c, side * r * 0.62, middle + 0.026),
                (c + 0.014, side * r * 0.5, middle + 0.021),
                (c + 0.014, side * r * 0.56, middle + 0.011),
                (c, side * r * 0.74, middle + 0.013),
            ]
            add(m, pane, (54, 70, 94), (0.35, side * 0.8, 0.48))


def _engines(m: Model, e: Era, h: float, wide: float, z: float) -> None:
    """Plane engines on yellow stands: radial ones with red cowlings and their propellers by, and
    from the jets' age big silver ones, blue fans in their mouths."""
    jet = e.generation >= 6
    count = {5: 3, 6: 3, 7: 4}[e.generation]
    step = (2 * h - 0.03) / count
    r = {5: 0.042, 6: 0.04, 7: 0.053}[e.generation]
    middle = z + 0.022 + r
    for k in range(count):
        u = -h + 0.015 + step * (k + 0.5)
        half = min(0.072, step * 0.4)
        shell = SILVER if jet else (198, 56, 46)
        with m.coarse():
            m.box(
                (u - half, u + half),
                (-r * 0.8, r * 0.8),
                (middle - r * 0.8, middle + r * 0.8),
                shell,
            )
            m.box(
                (u - half * 0.7, u + half * 0.7),
                (-r * 0.5, r * 0.5),
                (middle - r, middle + r),
                shade(shell, 1.1),
            )
        if not keeping_fine():
            continue
        for a in (-half * 0.6, half * 0.5):
            _cradle(m, u + a, z, r * 0.7, 0.03)
        if jet:
            profile = (
                (r * 0.5, -half - 0.012),
                (r * 0.62, -half * 0.8),
                (r * 0.8, -half * 0.5),
                (r * 0.96, -half * 0.1),
                (r, half * 0.3),
                (r, half * 0.7),
                (r * 0.94, half),
            )
            bands = (
                (86, 82, 80),
                shade(shell, 0.72),
                shade(shell, 0.96),
                shell,
                shade((70, 112, 178), 1.0) if e.generation == 7 else shell,
                shade(shell, 1.06),
            )
            rolled(m, (u, 0.0, middle), profile, bands, sides=14, ends=(40, 42, 48), across=False)
            _fan(m, u + half + 0.0008, middle, r * 0.84, (104, 124, 150))
        else:
            profile = (
                (r * 0.45, -half),
                (r * 0.7, -half * 0.6),
                (r * 0.72, -half * 0.15),
                (r, -half * 0.12),
                (r * 1.02, half * 0.4),
                (r * 0.9, half * 0.62),
            )
            bands = ((96, 96, 100), (70, 70, 74), (150, 152, 156), shell, shade(shell, 1.12))
            rolled(m, (u, 0.0, middle), profile, bands, sides=14, ends=(46, 46, 50), across=False)
            _fan(m, u + half * 0.62 + 0.0008, middle, r * 0.8, (150, 152, 158), 9)
            rolled(
                m,
                (u + half * 0.62, 0.0, middle),
                ((r * 0.3, 0.0), (r * 0.24, 0.01), (0.002, 0.018)),
                (SILVER, SILVER),
                sides=9,
                across=False,
            )
            hub = u + half * 0.62 + 0.011
            for turn in (0.35, 0.35 + 2 * math.pi / 3, 0.35 + 4 * math.pi / 3):
                c, s = math.cos(turn), math.sin(turn)
                blade: list[Vec3] = [(hub, 0.006 * -s, middle + 0.006 * c), (hub, r * 1.3 * c - 0.005 * s, middle + r * 1.3 * s + 0.005 * c),
                                     (hub, r * 1.3 * c + 0.005 * s, middle + r * 1.3 * s - 0.005 * c), (hub, 0.006 * s, middle - 0.006 * c)]  # fmt: skip
                for out in (1.0, -1.0):
                    add(
                        m,
                        [(a + out * 0.0005, b, d) for a, b, d in blade],
                        (70, 68, 66),
                        (out, 0, 0),
                    )


def _fan(m: Model, u: float, middle: float, r: float, color: RGB, blades: int = 12) -> None:
    """A fan seen in an engine's mouth."""
    ring, _ = circle(blades)
    for k in range(blades):
        (c0, s0), (c1, s1) = ring[k], ring[k + 1]
        tint = shade(color, 1.0 if k % 2 else 0.62)
        add(
            m,
            [(u, 0.0, middle), (u, r * c0, middle + r * s0), (u, r * c1, middle + r * s1)],
            tint,
            (1.0, 0.0, 0.0),
        )
    add(
        m,
        [(u + 0.0005, r * 0.24 * c, middle + r * 0.24 * s) for c, s in ring[:-1]],
        (232, 234, 238),
        (1.0, 0.0, 0.0),
    )


def _wings(m: Model, e: Era, h: float, wide: float, z: float) -> None:
    """A pair of wings standing on their front edges in a yellow frame, tapering to their tips, with
    ribs, the cut-outs for wheels and the maker's mark."""
    jet = e.generation >= 6
    root, tip, high = -h + 0.02, h - 0.02, 0.118 if e.generation < 7 else 0.132
    for side in (1.0, -1.0):
        v = side * 0.03
        low = z + 0.008
        with m.coarse():
            m.box(
                (root, (root + tip) / 2),
                (min(v, v + side * 0.01), max(v, v + side * 0.01)),
                (low, low + high),
                SILVER,
            )
            m.box(
                ((root + tip) / 2, tip),
                (min(v, v + side * 0.01), max(v, v + side * 0.01)),
                (low, low + high * 0.6),
                SILVER,
            )
        if not keeping_fine():
            continue
        cuts = 7
        for n in range(cuts):
            a, b = (root + (tip - root) * p / cuts for p in (n, n + 1))
            ha, hb = (high * (1 - (0.62 if jet else 0.5) * p / cuts) for p in (n, n + 1))
            base = low
            for out, at in ((side, v + side * 0.008), (-side, v - side * 0.004)):
                panel: list[Vec3] = [
                    (a, at, base),
                    (b, at, base),
                    (b, at, base + hb),
                    (a, at, base + ha),
                ]
                add(m, panel, shade(SILVER, 0.96 + 0.07 * (n % 2)), (0, out, 0))
            at = v + side * 0.0086
            on_side(
                m,
                (a, a + PEN[0]),
                (base + 0.003, base + min(ha, hb) - 0.002),
                at,
                side,
                shade(SILVER, 0.72),
            )
            on_side(
                m,
                (a + 0.002, b - 0.002),
                (base + hb * 0.72, base + hb * 0.72 + PEN[1]),
                at,
                side,
                shade(SILVER, 0.78),
            )
            edge: list[Vec3] = [
                (a, v - side * 0.004, base + ha),
                (b, v - side * 0.004, base + hb),
                (b, v + side * 0.008, base + hb),
                (a, v + side * 0.008, base + ha),
            ]
            add(m, edge, shade(SILVER, 1.16), (0.0, 0.0, 1.0))
        mark = root + (tip - root) * 0.36
        ring, _ = circle(14)
        for share, tint, lift in (
            (1.0, (214, 60, 50), 0.0),
            (0.68, (246, 246, 246), 0.0004),
            (0.38, (46, 86, 170), 0.0008),
        ):
            rr = 0.024 * share
            add(
                m,
                [
                    (mark + rr * c, v + side * (0.009 + lift), z + 0.056 + rr * 1.02 * s)
                    for c, s in ring[:-1]
                ],
                tint,
                (0, side, 0),
            )
    if keeping_fine():
        for u in (-h * 0.72, 0.0, h * 0.66):
            tall = 0.13 * (1 - 0.3 * (u + h) / h)
            block(
                m, (u - 0.004, u + 0.004), (-0.05, 0.05), (z, z + 0.0085), STAND, shade(STAND, 1.2)
            )
            for side in (1.0, -1.0):
                v = side * 0.046
                block(
                    m,
                    (u - 0.004, u + 0.004),
                    (v - 0.003, v + 0.003),
                    (z + 0.0085, z + tall * 0.62),
                    STAND,
                    shade(STAND, 1.2),
                )


PLANE_LOADS: dict[str, Callable[[Model, Era, float, float, float], None]] = {
    "fuselage": _fuselage,
    "engines": _engines,
    "wings": _wings,
}


def vehicles(m: Model, good: Good, full: bool, e: Era, part: str = "") -> None:
    """What stands over the frame of a wagon for vehicles: its decks and, when it is loaded, what
    it carries, of the planes one `part`."""
    if good == Good.CARS:
        _motor_rack(m, full, e)
    elif good == Good.TANKS:
        _tank_flat(m, full, e)
    else:
        _plane_flat(m, full, e, part or "fuselage")
