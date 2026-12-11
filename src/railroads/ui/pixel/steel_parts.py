"""What the steel wagons from 1931 on (railroads.ui.pixel.steel_wagons) are built of: ribbed and
riveted sides, rust and grime, pressed ends, sliding doors, roofs with a running board, the frames
under them, and the bands, names and round emblems painted on them.

Sizes are in model cells, as in railroads.ui.pixel.trains: u along the track, v across it, z up
from the rails.
"""

import itertools
import math

from railroads.sim.goods import Good
from railroads.ui.pixel.models import RGB, Model, Vec3, keeping_fine, shade
from railroads.ui.pixel.wagon_bodies import (
    BRIGHT_IRON,
    DOT,
    IRONWORK,
    STEEL_FRAME,
    chassis,
    frame_on_bogies,
    lengths,
    mixed,
    painted,
)
from railroads.ui.pixel.wagon_doors import picture
from railroads.ui.pixel.wagon_emblems import emblem_of, ground_of
from railroads.ui.pixel.wagon_eras import Era
from railroads.ui.pixel.wagon_letters import lettering, width
from railroads.ui.pixel.wagon_paint import Sign
from railroads.ui.pixel.wagon_shapes import (
    add,
    block,
    circle,
    flat,
    on_end,
    on_side,
    roll,
    skin,
)

RUST: RGB = (146, 86, 56)
STEEL_FLOOR: RGB = (112, 108, 104)
WHEEL_STEEL: RGB = (116, 112, 110)
ALUMINIUM: RGB = (186, 190, 194)

# A pixel of the closest zoom on a sharp screen, up a side and along it.
ALONG, UP = DOT
# A line a pixel wide, along or up, as the painter takes in the finer pixels its edges lie on.
HAIR = 0.0039


def running_gear(
    m: Model, e: Era, h: float, paint: RGB = STEEL_FRAME, solebars: bool = True
) -> None:
    """What a steel wagon runs on: two axles on pressed wheels, or two bogies, with the brake's
    cylinder and air tank hung between them. A wagon on bogies with a beam of its own along its
    sides has no `solebars` to be seen."""
    if not e.bogies:
        chassis(m, e, h, paint)
    else:
        frame_on_bogies(m, e, h, paint, WHEEL_STEEL, solebars=solebars)
    if not keeping_fine():
        return
    top = e.floor - 0.02
    reach = h * 0.2 if not e.bogies else (h - 0.2) * 0.5
    for side in (1.0, -1.0):
        low, high = sorted((side * 0.02, side * (e.wide - 0.022)))
        block(
            m,
            (-reach, -reach + 0.044),
            (low, high),
            (top - 0.019, top),
            (88, 86, 88),
            (116, 112, 112),
        )
        block(m, (reach - 0.03, reach), (low, high), (top - 0.014, top), (70, 68, 70), (98, 94, 94))
        if e.bogies:
            for a, b in lengths(-h + 0.2, h - 0.2, 0.1):
                on_side(
                    m,
                    (a, b),
                    (top - 0.0245, top - 0.0215),
                    side * (e.wide - 0.03),
                    side,
                    BRIGHT_IRON,
                )


def steel_side(
    m: Model,
    span: tuple[float, float],
    z: tuple[float, float],
    wide: float,
    paint: RGB,
    pitch: float = 0.054,
    worn: float = 1.0,
    rail: bool = True,
) -> None:
    """A stretch of a wagon's two steel sides: pressed ribs `pitch` apart that catch the light on
    one edge and cast a shadow on the other, a rail along the top, grime along the foot, and
    streaks of rust where it is `worn`."""
    (a, b), (z0, z1) = span, z
    seed = int((a + 2) * 997)
    for out in (1.0, -1.0):
        on_side(m, span, z, out * wide, out, paint)
    patches = [(a, b, z0, z0 + (z1 - z0) * 0.16, shade(paint, 0.86))]
    for k in range(int((b - a) / 0.036 * worn)):
        if roll(seed, k) < 0.46:
            at = a + 0.006 + (b - a - 0.012) * roll(seed, k, 1)
            low = z0 + (z1 - z0) * 0.5 * roll(seed, k, 2)
            tint = mixed(paint, RUST, 0.3 + 0.3 * roll(seed, k, 3))
            long, tall = (
                ALONG * (1 + int(3 * roll(seed, k, 4))),
                UP * (1 + int(3 * roll(seed, k, 5))),
            )
            patches.append((at, min(b - 0.002, at + long), low, low + tall, tint))
    count = max(1, round((b - a) / pitch))
    for k in range(count + 1):
        u = a + (b - a) * k / count
        light = min(max(u - ALONG, a), b - 2 * ALONG)
        patches.append((light, light + HAIR, z0, z1, shade(paint, 1.34)))
        patches.append((light + ALONG, light + ALONG + HAIR, z0, z1, shade(paint, 0.66)))
    if rail:
        patches.append((a, b, z1 - UP * 1.2, z1, shade(paint, 1.26)))
    painted(m, patches, wide, 0.0004)
    with m.finest():
        dots = max(2, round((b - a) / (ALONG * 3)))
        for k in range(dots):
            u = a + (b - a) * (k + 0.5) / dots
            painted(
                m,
                [(u, u + HAIR, z0 + UP * 0.8, z0 + UP * 0.8 + HAIR, shade(paint, 1.36))],
                wide,
                0.0014,
            )


def pressed_ends(
    m: Model, h: float, wide: float, z: tuple[float, float], paint: RGB, ribs: int = 6
) -> None:
    """A steel body's two ends, pressed into ribs across them, with a ladder up one side."""
    z0, z1 = z
    for end, out in ((h, 1.0), (-h, -1.0)):
        on_end(m, end, (-wide, wide), z, out, shade(paint, 0.94))
        for k in range(ribs):
            low = z0 + (z1 - z0) * (k + 0.5) / ribs
            on_end(
                m,
                end + out * 0.0005,
                (-wide + 0.006, wide - 0.006),
                (low, low + HAIR),
                out,
                shade(paint, 1.22),
            )
            on_end(
                m,
                end + out * 0.0005,
                (-wide + 0.006, wide - 0.006),
                (low - UP, low - UP + HAIR),
                out,
                shade(paint, 0.66),
            )
        for v in (-wide, wide - 0.0045):
            on_end(m, end + out * 0.0008, (v, v + 0.0045), z, out, shade(paint, 1.1))
        v = out * (wide - 0.027)
        for k in range(5):
            low = z0 + 0.012 + (z1 - z0 - 0.024) * k / 4
            block(
                m,
                tuple(sorted((end, end + out * 0.005))),
                tuple(sorted((v, v + out * 0.02))),
                (low, low + 0.0028),
                BRIGHT_IRON,
            )


def steel_roof(
    m: Model, h: float, wide: float, z: tuple[float, float], color: RGB, pitch: float = 0.085
) -> None:
    """A low arched roof of steel sheets, their joints standing up across it, with a running board
    along its ridge."""
    eaves, crown = z
    half, arc = wide + 0.003, 6
    cuts: list[tuple[float, bool]] = [(-h - 0.003, False)]
    inner = lengths(-h, h, pitch)
    for k, (_, b) in enumerate(inner):
        if k + 1 < len(inner):
            cuts += [(b - 0.0018, False), (b + 0.0018, True)]
    cuts.append((h + 0.003, False))
    sections = [
        (
            u,
            [
                (half * math.cos(math.pi * j / arc), eaves + (crown - eaves) * math.sin(math.pi * j / arc) ** 0.85)
                for j in range(arc + 1)
            ],
        )
        for u, _ in cuts
    ]  # fmt: skip
    skin(
        m, sections, lambda i, j: shade(color, 1.2 if cuts[i + 1][1] else 0.97 + 0.06 * roll(i, j))
    )
    for a, b in lengths(-h + 0.01, h - 0.01, 0.05):
        for v in (-0.0145, 0.0105):
            flat(m, (a, b), (v, v + 0.004), crown + 0.0012, shade(color, 0.74))
        flat(
            m,
            (a, b),
            (-0.0105, 0.0105),
            crown + 0.0042,
            shade(color, 1.22 * (0.96 + 0.08 * roll(int(a * 997)))),
        )
    for a, b in lengths(-h, h, 0.07):
        for out in (1.0, -1.0):
            edge = tuple(sorted((out * half, out * (half + 0.0014))))
            block(
                m,
                (a, b),
                edge,
                (eaves - 0.004, eaves + 0.001),
                shade(color, 0.56),
                shade(color, 0.8),
            )


def far_body(
    m: Model, h: float, wide: float, z: tuple[float, float], paint: RGB, roof: RGB, crown: float
) -> None:
    """A covered body far out, with its roof."""
    with m.coarse():
        m.box((-h, h), (-wide, wide), z, paint)
        m.box((-h - 0.003, h + 0.003), (-wide - 0.003, wide + 0.003), (z[1], crown), roof)


def steel_door(
    m: Model, span: tuple[float, float], z: tuple[float, float], wide: float, paint: RGB
) -> None:
    """A sliding door of steel, ribbed across, on rails above and below, with a long handle."""
    (a, b), (z0, z1) = span, z
    patches = [
        (a, b, z0, z1, shade(paint, 0.6)),
        (a + ALONG, b - ALONG, z0 + UP * 0.6, z1 - UP * 0.6, shade(paint, 1.05)),
    ]
    for k in range(1, 5):
        at = z0 + (z1 - z0) * k / 5
        patches.append((a + ALONG * 2, b - ALONG * 2, at, at + HAIR, shade(paint, 1.34)))
        patches.append((a + ALONG * 2, b - ALONG * 2, at - UP, at - UP + HAIR, shade(paint, 0.7)))
    middle = (z0 + z1) / 2
    patches.append(
        (a + ALONG * 1.6, a + ALONG * 1.6 + HAIR, middle - 0.022, middle + 0.016, BRIGHT_IRON)
    )
    painted(m, patches, wide, 0.0026)


def door_rails(
    m: Model, span: tuple[float, float], z: tuple[float, float], wide: float, cut: float
) -> None:
    """The rails a door slides along, above it and below, in lengths that end at `cut`."""
    a, b = span
    for c, d in ((a, cut), (cut, b)):
        for at in (z[0] - 0.001, z[1] - 0.0052):
            painted(m, [(c, d, at, at + UP * 0.9, IRONWORK)], wide, 0.0044)


def name_band(
    m: Model,
    sign: Sign,
    span: tuple[float, float],
    z: tuple[float, float],
    wide: float,
    most: int = 2,
    only: float = 0.0,
) -> None:
    """A name in the middle of a stretch of both sides, or of the `only` one that looks the way it
    says, in letters as big as fit in it and in the height `z`."""
    (a, b), (z0, z1) = span, z
    room, high = b - a - 2 * ALONG, (z1 - z0) / UP
    for size, block_, bold, tall in (
        (3, True, False, 15),
        (2, True, False, 10),
        (1, False, True, 7),
        (1, False, False, 7),
        (1, True, False, 5),
    ):
        if size <= most and tall <= high and width(sign.name, block_, bold) * size * ALONG <= room:
            break
    at = ((a + b) / 2, (z0 + z1) / 2)
    lettering(m, sign.name, at, wide + 0.003, sign.ink, size, block_, bold=bold, only=only)


def emblem(
    m: Model,
    good: Good,
    at: tuple[float, float],
    radius: float,
    wide: float,
    ring: RGB,
    size: int = 1,
) -> None:
    """A round emblem on both sides of a car with a picture of its good in it, each dot of it `size`
    pixels, `at` (u, z) on the side that looks left and the other way round on the other."""
    thing = emblem_of(good)
    if thing is None:
        return
    corners, _ = circle(14)
    u, z = at
    for out in (1.0, -1.0):
        for share, lift, tint in ((1.0, 0.003, ring), (0.82, 0.0033, ground_of(good))):
            disc: list[Vec3] = [
                (out * u + radius * share * c, out * (wide + lift), z + radius * share * 1.02 * s)
                for c, s in corners[:-1]
            ]
            add(m, disc, tint, (0, out, 0))
    long, tall = thing.size
    spot = (u - (long * size - 1) * ALONG / 2, z - (tall * size - 1) * UP / 2)
    with m.finest() if size == 1 else m.fine():
        picture(m, thing, spot, wide + 0.0038, size=size)


def low_edge(m: Model, h: float, wide: float, z: float, color: RGB) -> None:
    """The edge of a steel floor along both sides and across both ends."""
    for a, b in lengths(-h, h, 0.08):
        for out in (1.0, -1.0):
            on_side(m, (a, b), (z - 0.009, z), out * wide, out, color)
            flat(
                m,
                (a, b),
                tuple(sorted((out * (wide - 0.004), out * wide))),
                z + 0.0002,
                shade(color, 1.3),
            )
    for end, out in ((h, 1.0), (-h, -1.0)):
        on_end(m, end, (-wide, wide), (z - 0.009, z), out, color)


def steel_floor(m: Model, h: float, wide: float, z: float, color: RGB = STEEL_FLOOR) -> None:
    """A floor of steel plates, or of planks laid across it."""
    for k, (a, b) in enumerate(lengths(-h, h, 0.045)):
        for side in ((-wide, 0.0), (0.0, wide)):
            flat(m, (a, b), side, z, shade(color, 0.92 + 0.14 * roll(k, int(side[0] * 99))))


def steel_walls(
    m: Model,
    h: float,
    wide: float,
    z: tuple[float, float],
    paint: RGB,
    full: bool,
    pitch: float = 0.054,
    thick: float = 0.0055,
    bays: int = 3,
) -> None:
    """The sides and ends of an open steel body, ribbed outside, and its rusty inside when it
    stands empty."""
    z0, z1 = z
    inner, inside = wide - thick, mixed(shade(paint, 0.72), RUST, 0.4)
    with m.coarse():
        m.box((-h, h), (-wide, wide), z, paint)
        if not full:
            m.box(
                (-h + 0.02, h - 0.02),
                (-wide + 0.014, wide - 0.014),
                (z1 - 0.001, z1 + 0.001),
                shade(inside, 0.7),
            )
    if not keeping_fine():
        return
    for a, b in lengths(-h, h, 2 * h / bays + 1e-6):
        steel_side(m, (a, b), z, wide, paint, pitch)
        for c, d in lengths(a, b, 0.07):
            for out in (1.0, -1.0):
                flat(
                    m,
                    (c, d),
                    tuple(sorted((out * inner, out * wide))),
                    z1 + 0.0002,
                    shade(paint, 1.3),
                )
                if not full:
                    tint = shade(inside, 0.9 + 0.2 * roll(int(c * 997), int(out)))
                    on_side(m, (c, d), (z0 + 0.002, z1), out * inner, -out, tint)
    for end, out in ((h, 1.0), (-h, -1.0)):
        on_end(m, end, (-wide, wide), z, out, shade(paint, 0.94))
        for v in (-wide, -wide * 0.36, wide * 0.36 - 0.004, wide - 0.004):
            on_end(m, end + out * 0.0005, (v, v + 0.004), z, out, shade(paint, 1.2))
        flat(
            m,
            tuple(sorted((end, end - out * thick))),
            (-wide, wide),
            z1 + 0.0004,
            shade(paint, 1.3),
        )
        if not full:
            on_end(
                m, end - out * thick, (-inner, inner), (z0 + 0.002, z1), -out, shade(inside, 0.96)
            )
    if full:
        for a, b in lengths(-h + thick, h - thick, 0.06):
            for side in ((-inner, 0.0), (0.0, inner)):
                flat(m, (a, b), side, z1 - 0.003, (46, 40, 36))
    else:
        steel_floor(m, h - thick, inner, z0 + 0.002, mixed(STEEL_FLOOR, RUST, 0.45))


def data_panel(m: Model, text: str, at: tuple[float, float], wide: float, paint: RGB) -> None:
    """A little black panel with a wagon's number in white, low on both its sides."""
    u, z = at
    half = (width(text, True) / 2 + 1.4) * ALONG
    for out in (1.0, -1.0):
        on_side(
            m,
            tuple(sorted((out * u - half, out * u + half))),
            (z - 3.6 * UP, z + 3.6 * UP),
            out * (wide + 0.002),
            out,
            mixed(paint, (26, 24, 26), 0.8),
        )
        lettering(m, text, (out * u, z), wide + 0.0026, (236, 234, 226), block=True, only=out)


def number_of(good: Good, digits: int = 4) -> str:
    low = 10 ** (digits - 1)
    return str(
        low + int((9 * low - 1) * roll(len(good.value), ord(good.value[0]), ord(good.value[-1])))
    )


def outlined(
    m: Model, outline: list[tuple[float, float]], wide: float, color: RGB, top: RGB | None = None
) -> None:
    """A shape drawn round `outline`, (u, z) points in order, stood across the track `wide` each
    way: its two flat sides and the edges between them that can be seen."""
    cu = sum(u for u, _ in outline) / len(outline)
    cz = sum(z for _, z in outline) / len(outline)
    for out in (1.0, -1.0):
        add(m, [(u, out * wide, z) for u, z in outline], color, (0, out, 0))
    for (au, az), (bu, bz) in itertools.pairwise([*outline, outline[0]]):
        du, dz = bu - au, bz - az
        size = math.hypot(du, dz)
        if size < 1e-9:
            continue
        nu, nz = dz / size, -du / size
        if nu * ((au + bu) / 2 - cu) + nz * ((az + bz) / 2 - cz) < 0:
            nu, nz = -nu, -nz
        if nz > -0.5:
            edge: list[Vec3] = [(au, -wide, az), (bu, -wide, bz), (bu, wide, bz), (au, wide, az)]
            add(m, edge, top or shade(color, 1.1), (nu, 0.0, nz))
