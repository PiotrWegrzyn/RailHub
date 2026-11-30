"""An airport filling its whole cell, measured in metres by the house (parts.METRE) and drawn as
solid models: a runway across the front of the cell, a parallel taxiway behind it, and behind
that the apron with the glass-vaulted terminal, its jet bridges and an airliner at its gate, the
control tower, a hangar, and the car park and the road in on the terminal's landside."""

import itertools
import math
import random
from collections.abc import Sequence

from railroads.ui.pixel.art import grounds
from railroads.ui.pixel.art.air_and_sushi import (
    AP_BLUE_LIGHT,
    AP_CAR_COLOURS,
    AP_LIVERY,
    AP_RED,
    AP_YELLOW,
    Terminal,
    _ap_baggage_train,
    _ap_belt_loader,
    _ap_bus,
    _ap_car,
    _ap_columns,
    _ap_depth,
    _ap_fence,
    _ap_fin_badge,
    _ap_floodlight,
    _ap_link,
    _ap_roof,
    _ap_rotunda,
    _ap_show_groups,
    _ap_terminal_walls,
    _ap_tree,
    _ap_tunnel,
)
from railroads.ui.pixel.art.aircraft import (
    AIR_SITE,
    AIR_TYRE,
    AIR_TYRE_MARK,
    JET,
    Airframe,
    AirPose,
    Facet,
    Hangar,
    Livery,
    _air_airframe_parts,
    _air_arc_mark,
    _air_cast,
    _air_hangar,
    _air_hexagon,
    _air_propeller,
    _air_show,
    _air_solid,
    _air_stain,
    _air_stairs,
    _air_tanker,
    _air_thrown,
    _air_tower,
    _air_tube,
    _air_tug,
    _air_wheel,
    _air_windsock,
    _air_wing_at,
    _air_within,
)
from railroads.ui.pixel.art.painter import RGB, Painter, Point, Sprite, shade
from railroads.ui.pixel.art.parts import METRE, _bar

M = METRE
ROOT2 = math.sqrt(2)

type AB = tuple[float, float]
type UV = tuple[float, float]
type P3 = tuple[float, float, float]

# The ground of the airport in metres (a, b) from the middle of its cell: `a` across the screen
# to the right, `b` down it towards the eye. The cell reaches APH_HALF either way across and its
# corners APH_CORNER up and down, inside the roads round it; the paved ground keeps APH_K of
# that.
APH_HALF = 33.0 / (ROOT2 * M)
APH_CORNER = APH_HALF * 2 / math.sqrt(3)
APH_K = 0.965

# The runway (a0, a1, b0, b1) across the front of the cell, the parallel taxiway behind it with
# its links (a0, a1) to the runway's ends and to the apron, and the front edge of the apron.
APH_RUNWAY = (-24.6, 24.6, 11.4, 20.4)
APH_TAXIWAY = (-23.4, 23.4, 5.3, 8.7)
APH_RUNWAY_LINKS = ((-23.4, -19.4), (19.4, 23.4))
APH_APRON_LINKS = ((-13.0, -9.0), (14.8, 18.8))
APH_APRON_EDGE = 3.4

APH_PAINT: RGB = (236, 236, 230)
APH_EDGE_LIGHT: RGB = (255, 240, 190)
APH_GREEN_LIGHT: RGB = (80, 230, 110)
APH_RED_LIGHT: RGB = (244, 56, 44)
APH_RUBBER: RGB = (40, 40, 42)

# A second airline: white over a green cheatline, with a green fin.
APH_LIVERY_B = Livery(
    crown=(244, 245, 247),
    cheat=(32, 120, 92),
    belly=(206, 210, 218),
    fin=(30, 112, 88),
    wing=(196, 202, 210),
    engine=(236, 238, 242),
    gloss=0.6,
)

# A light aircraft of four seats, its wing on top of the cabin.
APH_LIGHT = Airframe(
    length=8.3,
    span=11.0,
    girth=1.3,
    nose=0.17,
    tail=0.5,
    wing_x=1.0,
    root=1.6,
    tip=1.3,
    sweep=0.05,
    wing_z=0.42,
    dihedral=0.2,
    thick=0.2,
    engines=(),
    jet=False,
    fin_high=1.4,
    fin_root=1.5,
    fin_tip=0.7,
    fin_sweep=0.9,
    tail_span=3.4,
    tail_root=0.9,
    tail_tip=0.6,
    tail_sweep=0.2,
    windows=(0.55, 0.75, -0.9, 0.0),
)
APH_LIGHT_LIVERY = Livery(
    crown=(246, 246, 244),
    cheat=(196, 44, 40),
    belly=(234, 234, 232),
    fin=(196, 44, 40),
    wing=(244, 244, 242),
    engine=(246, 246, 244),
    gloss=0.4,
)

APH_DIGITS = {
    "0": ("111", "101", "101", "101", "111"),
    "2": ("111", "001", "111", "100", "111"),
    "7": ("111", "001", "010", "010", "010"),
    "9": ("111", "101", "111", "001", "111"),
}


def _aph_uv(a: float, b: float) -> UV:
    """The ground (u, v) of the works at (a, b)."""
    return 22.5 + (a + b) / ROOT2, 22.5 + (a - b) / ROOT2


def _aph_ab(u: float, v: float) -> AB:
    """The ground (a, b) of the works at (u, v)."""
    return (u + v - 45) / ROOT2, (u - v) / ROOT2


def _aph_at(a: float, b: float, z: float = 0.0) -> Point:
    return AIR_SITE.at(*_aph_uv(a, b), z)


def _aph_heading(da: float, db: float) -> float:
    """The heading (degrees from u towards v) of the way (da, db)."""
    du, dv = (da + db) / ROOT2, (da - db) / ROOT2
    return math.degrees(math.atan2(dv, du))


def _aph_steps(a: float, b: float, n: int) -> list[float]:
    return [a + (b - a) * k / n for k in range(n + 1)]


def _aph_lay_uv(p: Painter, points: Sequence[UV], surface: str, seed: int) -> list[UV]:
    """`surface` laid inside a kerb over the part of the outline `points` (u, v) inside the
    cell; that part."""
    shape = _air_within(points, APH_K)
    if shape:
        grounds.lay_ground(p, AIR_SITE, shape, surface, kerb=True, seed=seed)
    return shape


def _aph_lay(p: Painter, points: Sequence[AB], surface: str, seed: int) -> list[UV]:
    """`surface` laid inside a kerb over the part of the outline `points` (a, b) inside the
    cell; that part in (u, v)."""
    return _aph_lay_uv(p, [_aph_uv(a, b) for a, b in points], surface, seed)


def _aph_box(a0: float, a1: float, b0: float, b1: float) -> list[AB]:
    return [(a0, b0), (a1, b0), (a1, b1), (a0, b1)]


def _aph_paint(p: Painter, points: Sequence[AB], colour: RGB) -> None:
    """A flat patch of paint on the ground over the outline `points` (a, b)."""
    p.polygon([_aph_at(a, b) for a, b in points], colour)


def _aph_line(p: Painter, s: AB, e: AB, wide: float, colour: RGB) -> None:
    """A painted line `wide` metres across on the ground from `s` to `e` (a, b)."""
    long = math.dist(s, e) or 1.0
    na, nb = -(e[1] - s[1]) / long * wide / 2, (e[0] - s[0]) / long * wide / 2
    _aph_paint(
        p,
        [(s[0] + na, s[1] + nb), (e[0] + na, e[1] + nb), (e[0] - na, e[1] - nb)]
        + [(s[0] - na, s[1] - nb)],
        colour,
    )


def _aph_uv_line(p: Painter, s: UV, e: UV, wide: float, colour: RGB) -> None:
    """A painted line `wide` metres across on the ground from `s` to `e` (u, v)."""
    _aph_line(p, _aph_ab(*s), _aph_ab(*e), wide, colour)


def _aph_lamp(p: Painter, a: float, b: float, colour: RGB, high: float = 0.35) -> None:
    """A runway or taxiway light on a short stalk: a lens glowing in `colour`, with a halo."""
    x, y = _aph_at(a, b)
    top = y - high * M
    p.soft([(x - 0.45 * M, top - 0.3 * M, x + 0.45 * M, top + 0.2 * M)], colour, 0.4, 0.25)
    _bar(p, (x, y), (x, top), 0.08 * M, (60, 62, 68))
    r = 0.17 * M
    p.blob(x - r, top - r, x + r, top + r, colour)
    p.blob(x - r * 0.45, top - r * 0.6, x + r * 0.45, top + r * 0.3, shade(colour, 1.4))


# The runway -------------------------------------------------------------------------------


def _aph_digit(p: Painter, glyph: str, top: float, left: float, along: int, tall: float) -> None:
    """A digit of a runway's number painted on it, read by a pilot heading `along` (1 to the
    right, -1 to the left): its top `top` along the runway, its left side at `left` across it,
    `tall` metres long."""
    rows = APH_DIGITS[glyph]
    cell = tall / len(rows)
    wide = cell * 0.62
    for r, row in enumerate(rows):
        for c, on in enumerate(row):
            if on == "1":
                a0, a1 = top - along * r * cell, top - along * (r + 1) * cell
                b0, b1 = left + along * c * wide, left + along * (c + 1) * wide
                _aph_paint(p, _aph_box(a0, a1, b0, b1), APH_PAINT)


def _aph_runway(p: Painter) -> None:
    """The runway: dark asphalt in its kerb with white side stripes, a dashed centre line, the
    bars of its thresholds and its numbers at both ends, the white blocks of its aiming points,
    and the rubber the tyres of landing aircraft leave where they touch down."""
    a0, a1, b0, b1 = APH_RUNWAY
    _aph_lay(p, _aph_box(a0, a1, b0, b1), "asphalt", 7)
    p.glaze([_aph_at(a, b) for a, b in _aph_box(a0, a1, b0, b1)], (26, 26, 30), 0.32)
    mid = (b0 + b1) / 2
    rng = random.Random(5)
    for end, along in ((a0, 1), (a1, -1)):
        for k in range(9):
            a = end + along * (8.0 + k * 0.9 + rng.uniform(-0.3, 0.3))
            for db in (-1.5, -0.8, 0.8, 1.5):
                x, y = _aph_at(a, mid + db + rng.uniform(-0.2, 0.2))
                p.soft([(x - 1.0 * M, y - 0.2 * M, x + 1.0 * M, y + 0.2 * M)], APH_RUBBER, 0.3, 0.3)
    for b in (b0 + 0.5, b1 - 0.5):
        _aph_paint(p, _aph_box(a0 + 0.6, a1 - 0.6, b - 0.14, b + 0.14), APH_PAINT)
    a = a0 + 15.0
    while a < a1 - 15.5:
        _aph_paint(p, _aph_box(a, a + 2.4, mid - 0.14, mid + 0.14), APH_PAINT)
        a += 4.0
    for end, along in ((a0, 1), (a1, -1)):
        for side in (-1, 1):
            for k in range(4):
                c = mid + side * (0.7 + k * 0.85)
                _aph_paint(
                    p, _aph_box(end + along * 0.7, end + along * 3.7, c - 0.27, c + 0.27), APH_PAINT
                )
        number = "09" if along > 0 else "27"
        tall = 2.4
        width = tall / 5 * 0.62 * 3
        gap = 0.5
        top = end + along * (4.6 + tall)
        left = mid - along * (width + gap / 2)
        for k, glyph in enumerate(number):
            _aph_digit(p, glyph, top, left + along * k * (width + gap), along, tall)
        for side in (-1, 1):
            c = mid + side * 1.9
            _aph_paint(
                p, _aph_box(end + along * 10.5, end + along * 14.0, c - 0.5, c + 0.5), APH_PAINT
            )


def _aph_runway_lights(p: Painter, near: bool) -> None:
    """The runway's lights along its far edge or its near one, and across its ends in green."""
    a0, a1, b0, b1 = APH_RUNWAY
    b = b1 + 0.25 if near else b0 - 0.25
    for a in _aph_steps(a0 + 0.4, a1 - 0.4, 12):
        _aph_lamp(p, a, b, APH_EDGE_LIGHT)
    if not near:
        for end in (a0 - 0.3, a1 + 0.3):
            for b in _aph_steps(b0 + 0.9, b1 - 0.9, 5):
                _aph_lamp(p, end, b, APH_GREEN_LIGHT, 0.3)


def _aph_approach_lights(p: Painter) -> None:
    """The approach lights out past both ends of the runway: bars of white lamps on posts
    along its centre line, rising a little as they go out, with a wider crossbar."""
    a0, a1, b0, b1 = APH_RUNWAY
    mid = (b0 + b1) / 2
    limit = APH_HALF * 0.955
    for end, along in ((a0, -1), (a1, 1)):
        a = end + along * 1.3
        k = 0
        while abs(a) < limit:
            spread = _aph_steps(-1.6, 1.6, 4) if k == 2 else _aph_steps(-0.4, 0.4, 2)
            high = 0.8 + 0.2 * k
            _bar(p, _aph_at(a, mid), _aph_at(a, mid, high), 0.13 * M, (92, 94, 100))
            _bar(
                p,
                _aph_at(a, mid + spread[0], high),
                _aph_at(a, mid + spread[-1], high),
                0.12 * M,
                (70, 72, 78),
            )
            for db in spread:
                x, y = _aph_at(a, mid + db, high + 0.12)
                r = 0.17 * M
                p.soft(
                    [(x - 0.4 * M, y - 0.3 * M, x + 0.4 * M, y + 0.2 * M)],
                    (255, 250, 220),
                    0.45,
                    0.25,
                )
                p.blob(x - r, y - r, x + r, y + r, (255, 252, 232))
            a += along * 1.45
            k += 1


def _aph_papi(p: Painter, a: float, b: float) -> None:
    """The four lamp boxes beside the runway that tell a landing pilot whether the approach is
    too high or too low: low grey boxes on legs in a row out from the runway's edge, their
    lenses facing the approach, two showing white and two red."""
    for k in range(4):
        bb = b + k * 1.0
        pose = AirPose(*_aph_uv(a, bb), _aph_heading(1, 0), 0)
        for y in (-0.3, 0.3):
            _air_show(p, _air_solid(pose, -0.25, -0.15, y - 0.05, y + 0.05, 0, 0.35, (90, 92, 96)))
        _air_show(p, _air_solid(pose, -0.45, 0.35, -0.42, 0.42, 0.35, 0.85, (200, 202, 196), 0.2))
        colour = APH_PAINT if k < 2 else APH_RED_LIGHT
        for y in (-0.2, 0.2):
            x, yy = AIR_SITE.at(*pose.at(0.36, y, 0.6))
            r = 0.13 * M
            p.blob(x - r, yy - r, x + r, yy + r, colour)


# The taxiway ------------------------------------------------------------------------------


def _aph_taxiway(p: Painter) -> None:
    """The parallel taxiway behind the runway, its links to the runway's ends and to the apron:
    kerbed asphalt with a yellow centre line turning off along each link, and the yellow bars
    where aircraft hold short of the runway."""
    a0, a1, b0, b1 = APH_TAXIWAY
    rb0 = APH_RUNWAY[2]
    for la, lb in APH_RUNWAY_LINKS:
        _aph_lay(p, _aph_box(la, lb, b1 - 0.3, rb0 + 0.3), "asphalt", 11)
    for la, lb in APH_APRON_LINKS:
        _aph_lay(p, _aph_box(la, lb, APH_APRON_EDGE - 0.4, b0 + 0.3), "asphalt", 12)
    _aph_lay(p, _aph_box(a0, a1, b0, b1), "asphalt", 13)
    mid = (b0 + b1) / 2
    _aph_line(p, (a0 + 2.0, mid), (a1 - 2.0, mid), 0.22, AP_YELLOW)
    for la, lb in APH_RUNWAY_LINKS:
        c = (la + lb) / 2
        turn = 1 if c < 0 else -1
        _aph_line(p, (c + turn * 2.0, mid), (c, mid + 1.4), 0.22, AP_YELLOW)
        _aph_line(p, (c, mid + 1.4), (c, rb0 + 0.6), 0.22, AP_YELLOW)
        for k in range(2):
            b = rb0 - 1.6 + k * 0.45
            _aph_paint(p, _aph_box(la + 0.35, lb - 0.35, b, b + 0.2), AP_YELLOW)
        for a in _aph_steps(la + 0.5, lb - 0.9, 3):
            _aph_paint(p, _aph_box(a, a + 0.4, rb0 - 0.7, rb0 - 0.5), AP_YELLOW)
    for la, lb in APH_APRON_LINKS:
        c = (la + lb) / 2
        _aph_line(p, (c, APH_APRON_EDGE - 0.2), (c, mid - 1.4), 0.22, AP_YELLOW)
        for turn in (-1, 1):
            _aph_line(p, (c, mid - 1.4), (c + turn * 2.0, mid), 0.22, AP_YELLOW)


def _aph_taxiway_lights(p: Painter, near: bool) -> None:
    """Blue lamps along the taxiway's edges, leaving the links open."""
    a0, a1, b0, b1 = APH_TAXIWAY
    b = b1 + 0.2 if near else b0 - 0.2
    gaps = APH_RUNWAY_LINKS if near else APH_APRON_LINKS
    for a in _aph_steps(a0 + 0.3, a1 - 0.3, 14):
        if not any(lo - 0.6 < a < hi + 0.6 for lo, hi in gaps):
            _aph_lamp(p, a, b, AP_BLUE_LIGHT, 0.3)


def _aph_hold_sign(p: Painter, a: float, b: float) -> None:
    """A sign by a holding point: a red board with a white mark on two short legs."""
    pose = AirPose(*_aph_uv(a, b), _aph_heading(0, 1) + 90, 0)
    for x in (-0.5, 0.5):
        _air_show(p, _air_solid(pose, x - 0.06, x + 0.06, -0.06, 0.06, 0, 0.4, (90, 92, 96)))
    _air_show(p, _air_solid(pose, -0.75, 0.75, -0.12, 0.12, 0.4, 1.05, (200, 40, 36), 0.2))
    x, y = AIR_SITE.at(*pose.at(0, -0.13, 0.72))
    _bar(p, (x - 0.4 * M, y), (x + 0.4 * M, y), 0.18 * M, APH_PAINT)


# Aircraft ---------------------------------------------------------------------------------


def _aph_leg(top: P3, foot: P3, heading: float, wide: float = 0.13) -> Facet:
    """A gear leg from `top` down to `foot`, seen from either side."""
    h = math.radians(heading)
    du, dv = math.cos(h) * wide, math.sin(h) * wide
    return Facet(
        (
            (top[0] - du, top[1] - dv, top[2]),
            (top[0] + du, top[1] + dv, top[2]),
            (foot[0] + du, foot[1] + dv, foot[2]),
            (foot[0] - du, foot[1] - dv, foot[2]),
        ),
        (70, 72, 78),
    )


def _aph_hanging_wheel(pose: AirPose, x: float, z: float, r: float) -> list[Facet]:
    """A wheel hanging in the air at (x, 0, z) of an aircraft, its hub showing."""

    def rim(rr: float) -> tuple[P3, ...]:
        return tuple(
            pose.at(
                x + rr * math.cos(2 * math.pi * j / 14),
                0.0,
                z + rr * math.sin(2 * math.pi * j / 14),
            )
            for j in range(14)
        )

    return [Facet(rim(r), AIR_TYRE), Facet(rim(r * 0.45), (150, 152, 158))]


def _aph_gear(a: Airframe, pose: AirPose, nose_up: bool) -> list[Facet]:
    """The gear of `a` at `pose`: the main wheels on the ground on their legs, under the wing of
    an airliner or the cabin of a light aircraft, and the nose wheel on the ground too, or
    hanging under the nose when the aircraft rotates to take off."""
    r = a.girth / 2
    parts: list[Facet] = []
    wheel = 0.55 if a.jet else 0.3
    for side in (-1, 1):
        if a.jet:
            y = r * 1.35
            lead, chord, z = _air_wing_at(a, y)
            top = pose.at(lead - chord * 0.3, side * y, z)
        else:
            x = a.wing_x - a.root * 0.6
            top = pose.at(x, side * r * 1.9, -r * 0.55)
            parts.append(_aph_leg(pose.at(x, side * r * 0.5, -r * 0.7), top, pose.heading, 0.08))
        parts.append(_aph_leg(top, (top[0], top[1], wheel), pose.heading))
        parts += _air_wheel(AirPose(top[0], top[1], pose.heading, 0), 0, 0, wheel)
    x = a.length / 2 - a.length * a.nose * 1.6
    top = pose.at(x, 0, -r * 0.8)
    if nose_up:
        drop = 1.3
        parts.append(_aph_leg(top, pose.at(x, 0, -r * 0.8 - drop), pose.heading))
        parts += _aph_hanging_wheel(pose, x, -r * 0.8 - drop - 0.2, 0.4)
    else:
        nose = 0.4 if a.jet else 0.22
        parts.append(_aph_leg(top, (top[0], top[1], nose), pose.heading, 0.1))
        parts += _air_wheel(AirPose(top[0], top[1], pose.heading, 0), 0, 0, nose)
    return parts


def _aph_plane(
    a: Airframe, pose: AirPose, livery: Livery, nose_up: bool = False
) -> list[list[Facet]]:
    """An aircraft's parts in the order they are drawn, on its own gear."""
    groups = _air_airframe_parts(a, pose, livery)
    groups[0] = _aph_gear(a, pose, nose_up)
    return groups


def _aph_light_aircraft(pose: AirPose) -> list[list[Facet]]:
    """A light aircraft: a white high-winged four-seater with a red stripe and fin, struts from
    the wing down to the cabin, and a two-bladed propeller before a spinner at its nose."""
    a = APH_LIGHT
    groups = _aph_plane(a, pose, APH_LIGHT_LIVERY)
    r = a.girth / 2
    nose = a.length / 2
    struts = []
    for side in (-1, 1):
        top = pose.at(a.wing_x - 0.6, side * 2.5, a.wing_z * a.girth + 0.05)
        foot = pose.at(a.wing_x - 0.7, side * r * 0.95, -r * 0.35)
        struts.append(_aph_leg(top, foot, pose.heading, 0.06))
    spinner = _air_tube(
        pose,
        nose - 0.1,
        nose + 0.35,
        0,
        -0.05,
        ((0, 0.22), (0.6, 0.15), (1, 0.02)),
        (200, 40, 36),
        0.4,
        8,
    )
    prop = _air_propeller(pose, nose + 0.08, 0, -0.05, 0.9, 30)[:4]
    return [*groups, struts, spinner, prop]


def _aph_crew(p: Painter, u: float, v: float, vest: RGB, legs: RGB = (40, 46, 64)) -> None:
    """Someone 1.8 m tall standing at (u, v): ground crew in a bright vest with a silver stripe
    round it, or a traveller in a coat."""
    x, y = AIR_SITE.at(u, v)
    p.blob(x - 0.25 * M, y - 0.08 * M, x + 0.45 * M, y + 0.12 * M, (40, 40, 44))
    _bar(p, (x - 0.1 * M, y), (x - 0.1 * M, y - 0.85 * M), 0.18 * M, shade(legs, 0.9))
    _bar(p, (x + 0.1 * M, y), (x + 0.1 * M, y - 0.85 * M), 0.18 * M, shade(legs, 0.72))
    body = [(-0.25, 0.8), (0.25, 0.8), (0.22, 1.48), (-0.22, 1.48)]
    p.polygon([(x + a * M, y - b * M) for a, b in body], vest)
    dark = [(0.06, 0.8), (0.25, 0.8), (0.22, 1.48), (0.06, 1.48)]
    p.polygon([(x + a * M, y - b * M) for a, b in dark], shade(vest, 0.78))
    _bar(p, (x - 0.24 * M, y - 1.05 * M), (x + 0.24 * M, y - 1.05 * M), 0.08 * M, (214, 216, 220))
    p.blob(x - 0.13 * M, y - 1.76 * M, x + 0.13 * M, y - 1.46 * M, (226, 184, 152))
    p.blob(x - 0.13 * M, y - 1.8 * M, x + 0.13 * M, y - 1.64 * M, (66, 50, 40))


def _aph_hose(p: Painter, s: P3, e: P3) -> None:
    """A fuel hose sagging from the tanker `s` up to the wing `e`."""
    mid = ((s[0] + e[0]) / 2, (s[1] + e[1]) / 2, min(s[2], e[2]) - 0.6)
    points = [
        AIR_SITE.at(
            (1 - t) ** 2 * s[0] + 2 * t * (1 - t) * mid[0] + t**2 * e[0],
            (1 - t) ** 2 * s[1] + 2 * t * (1 - t) * mid[1] + t**2 * e[1],
            (1 - t) ** 2 * s[2] + 2 * t * (1 - t) * mid[2] + t**2 * e[2],
        )
        for t in _aph_steps(0, 1, 8)
    ]
    for a, b in itertools.pairwise(points):
        _bar(p, a, b, 0.12 * M, (30, 30, 34))


def _aph_show(p: Painter, groups: Sequence[Sequence[Facet]]) -> None:
    for group in groups:
        _air_show(p, group)


# The apron and the landside ---------------------------------------------------------------


def _aph_apron(p: Painter, t: Terminal) -> list[UV]:
    """The apron of concrete slabs in its kerb: before the terminal's airside wall, round its
    stand and on out to the hangar, its front edge along the taxiway; its outline (u, v)."""
    edge = APH_APRON_EDGE
    corner = _aph_ab(t.u1 - 0.2, t.v0 - 1.0)
    shape = [
        corner,
        (corner[0] + (edge - corner[1]), edge),
        (APH_HALF, edge),
        (APH_HALF, -APH_CORNER),
        _aph_ab(t.u1 - 0.2, t.v1 + 40),
    ]
    return _aph_lay(p, shape, "concrete", 3)


def _aph_dashed_uv(p: Painter, s: UV, e: UV, dash: float, wide: float, colour: RGB) -> None:
    """A dashed line on the ground from `s` to `e` (u, v), `dash` metres on and as much off."""
    long = math.dist(s, e)
    for k in range(int(long / (2 * dash))):
        f0, f1 = 2 * k * dash / long, (2 * k + 1) * dash / long
        _aph_uv_line(
            p,
            (s[0] + (e[0] - s[0]) * f0, s[1] + (e[1] - s[1]) * f0),
            (s[0] + (e[0] - s[0]) * f1, s[1] + (e[1] - s[1]) * f1),
            wide,
            colour,
        )


def _aph_stand(p: Painter, gate: AirPose, t: Terminal) -> None:
    """The gate's markings: the yellow lead-in line from the apron's link to the stop bars by
    the terminal, a red box where the jet bridge works and red lines clear of the wingtips; a
    service road under the roof's brim; and the marks of tyres and oil."""
    v = gate.v
    link = (APH_APRON_LINKS[1][0] + APH_APRON_LINKS[1][1]) / 2
    on_line = _aph_ab(t.u1 + 5.4, v)
    reach = link - on_line[0]
    _aph_line(p, on_line, (on_line[0] + reach, on_line[1] + reach), 0.25, AP_YELLOW)
    _aph_line(p, (link, on_line[1] + reach), (link, APH_APRON_EDGE - 0.2), 0.25, AP_YELLOW)
    for k in range(3):
        u = t.u1 + 4.2 + 0.9 * k
        _aph_uv_line(p, (u, v - 0.9), (u, v + 0.9), 0.3, AP_YELLOW)
    box = [(t.u1 + 3.0, t.v0 + 3.4), (t.u1 + 13.0, t.v0 + 3.4), (t.u1 + 13.0, v - 4.8)]
    box.append((t.u1 + 3.0, v - 4.8))
    for s, e in zip(box, [*box[1:], box[0]], strict=True):
        _aph_uv_line(p, s, e, 0.2, AP_RED)
    for k in range(6):
        vv = t.v0 + 4.0 + k * 1.5
        _aph_uv_line(p, (t.u1 + 3.3, vv), (t.u1 + 4.3, vv + 0.9), 0.16, AP_RED)
    for dv in (-16.0, 16.0):
        _aph_dashed_uv(p, (t.u1 + 3.0, v + dv), (t.u1 + 30.0, v + dv), 1.0, 0.15, AP_RED)
    for vv in (t.v0 + 0.3, t.v1 - 0.3):
        _aph_uv_line(p, (t.u1 + 0.3, vv), (t.u1 + 2.6, vv), 0.14, APH_PAINT)
    _aph_dashed_uv(p, (t.u1 + 2.6, t.v0 + 0.6), (t.u1 + 2.6, t.v1 - 0.4), 1.0, 0.14, APH_PAINT)
    within = [AIR_SITE.at(u, v) for u, v in _air_hexagon(APH_K - 0.02)]
    for (cu, cv), rr, s0, s1 in (
        ((gate.u + 6, gate.v - 6), 9.0, 120, 200),
        ((31.0, 30.0), 7.0, 190, 260),
    ):
        _air_arc_mark(p, (cu, cv), rr, s0, s1, 0.3, AIR_TYRE_MARK, within)
        _air_arc_mark(p, (cu + 0.5, cv + 0.6), rr, s0 + 5, s1 - 10, 0.25, AIR_TYRE_MARK, within)
    for u, vv, rr in ((gate.u - 4, gate.v + 1, 1.6), (gate.u + 3, gate.v - 1, 1.2), (34, 44, 1.3)):
        _air_stain(p, u, vv, rr)


def _aph_landside(p: Painter, t: Terminal) -> tuple[float, float, float, float]:
    """The landside before the terminal's end: a paved footway along its end wall, the drop-off
    lane running on past the terminal's corner, and the car park in white bays with the road in
    from the edge of the cell; the car park's (u0, u1, v0, v1)."""
    walk = (t.v0 - 1.8, t.v0)
    lane = (walk[0] - 3.6, walk[0])
    park = (t.u0 + 2.6, t.u1 + 2.8, 2.4, lane[0])
    road = (park[0] + 3.0, park[0] + 6.6)
    _aph_lay_uv(p, _aph_box(t.u0 + 0.4, t.u1 + 0.4, walk[0], walk[1]), "flagstones", 4)
    _aph_lay_uv(p, _aph_box(t.u0 + 1.2, t.u1 + 10.8, lane[0], lane[1]), "asphalt", 5)
    _aph_lay_uv(p, _aph_box(park[0], park[1], park[2], park[3]), "asphalt", 6)
    _aph_lay_uv(p, _aph_box(road[0], road[1], -30.0, park[2] + 0.5), "asphalt", 8)
    mid = (road[0] + road[1]) / 2
    for v in _aph_steps(-30, park[2] - 0.5, 20):
        dash = _aph_box(mid - 0.1, mid + 0.1, v, v + 0.9)
        if len(_air_within(dash, APH_K - 0.015)) >= 4:
            _aph_uv_line(p, (mid, v), (mid, v + 0.9), 0.14, APH_PAINT)
    _aph_dashed_uv(
        p, (t.u0 + 1.6, lane[0] + 1.8), (t.u1 + 10.4, lane[0] + 1.8), 0.8, 0.12, APH_PAINT
    )
    for row, reach in ((park[2] + 0.2, 2.6), (park[3] - 0.2, -2.6)):
        for u in _aph_steps(park[0] + 0.3, park[1] - 0.3, 4):
            _aph_uv_line(p, (u, row), (u, row + reach), 0.12, APH_PAINT)
    return park


def _aph_landside_life(
    p: Painter, park: tuple[float, float, float, float], t: Terminal, rng: random.Random
) -> None:
    """Travellers at the terminal's doors, the fence between the landside and the apron, trees
    by the car park, the cars parked in its two rows of bays and the airport bus at the kerb
    past the terminal's doors."""
    for u, v, coat in (
        (t.u1 - 1.0, t.v0 - 1.0, (150, 60, 50)),
        (t.u1 - 2.2, t.v0 - 0.7, (60, 80, 120)),
        (t.u0 + 2.4, t.v0 - 1.1, (90, 110, 70)),
    ):
        _aph_crew(p, u, v, coat, (50, 50, 56))
    _ap_fence(p, (t.u1 + 0.6, t.v0 - 1.2), (t.u1 + 14.6, t.v0 - 1.2))
    for u, v, high in ((-5.0, 12.6, 6.5), (-2.4, 8.8, 5.6), (-0.9, 5.0, 6.2)):
        _ap_tree(p, u, v, rng, high)
    u0, u1, v0, v1 = park
    picks = list(AP_CAR_COLOURS) * 2
    rng.shuffle(picks)
    cars = []
    for row, turn, empty in ((v0 + 1.6, 90, 1), (v1 - 1.6, -90, 3)):
        for k in range(4):
            if k == empty:
                continue
            u = u0 + 0.3 + (k + 0.5) * (u1 - u0 - 0.6) / 4 + rng.uniform(-0.1, 0.1)
            cars.append(AirPose(u, row + rng.uniform(-0.15, 0.15), turn + rng.uniform(-3, 3), 0))
    for k, pose in enumerate(sorted(cars, key=lambda c: c.v - c.u, reverse=True)):
        _ap_show_groups(p, _ap_car(pose, picks[k]))
    _ap_show_groups(p, _ap_bus(AirPose(t.u1 + 5.6, t.v0 - 3.6, 0, 0)))


def _aph_perimeter(p: Painter) -> None:
    """The airfield's fence along the two near edges of the cell, where the roads run."""
    k = 0.985
    corners = [
        (-APH_HALF * k, APH_CORNER * k / 2),
        (0.0, APH_CORNER * k),
        (APH_HALF * k, APH_CORNER * k / 2),
    ]
    for s, e in itertools.pairwise(corners):
        _ap_fence(p, _aph_uv(*s), _aph_uv(*e))


# The airport ------------------------------------------------------------------------------


def airport() -> Sprite:
    """An airport filling its cell: across its front a runway of dark asphalt with its white
    markings, its numbers and its lights, the approach lights out past its ends, and a jet
    rotating to take off along it; behind it a parallel taxiway lit in blue, a light aircraft
    turning off it to the runway; and behind that the apron, where an airliner in its airline's
    white, red and grey stands nosed in at the terminal, its jet bridge swung out to its door,
    with its tug, fuel tanker, belt loader and baggage train. The terminal is walled in glass
    under a vault of glass, its control tower rising behind it, a hangar stands at the apron's
    far end, and on the terminal's landside lie the drop-off lane with its bus, the car park and
    the road in."""
    rng = random.Random(11)
    p = Painter(72, 104, (36, 72))
    t = Terminal(-3.2, 4.8, 16.5, 40.0, wall=9.8, eave=10.2, brim=12.0, bulge=5.8, overhang=0.5)
    gate = AirPose(t.u1 + 18.4, 36.4, 180, 2.9)
    rot1 = (t.u1 + 3.4, gate.v - 9.6)
    rot2 = (t.u1 + 3.4, t.v0 + 2.0)
    cab1 = AirPose(gate.u - 11.2, gate.v - 3.65, 90, 2.4)
    cab2 = AirPose(rot2[0] + 4.2, rot2[1] - 3.6, -35, 3.4)
    tower = (t.u0 + 6.4, t.v1 + 5.6, 30.0)
    hangar = Hangar(30.2, 38.0, 42.0, 49.8, 6.4, 2.2, 5.4, beam=1.0, leaves=2, sign=2.6)
    run = AirPose(*_aph_uv(-4.5, 15.3), _aph_heading(-1, 0), 3.4, 9.0)
    light = AirPose(*_aph_uv(19.3, 6.0), _aph_heading(0.64, 0.77), 1.1)
    tug = _air_tug(AirPose(gate.u - 15.4, gate.v + 4.6, 160, 0))
    tanker_pose = AirPose(gate.u - 6.5, gate.v - 12.2, 180, 0)
    tanker = _air_tanker(tanker_pose)
    belt = _ap_belt_loader(AirPose(gate.u + 7.0, gate.v - 4.9, 90, 0), 1.7)
    train = _ap_baggage_train(AirPose(gate.u + 5.5, gate.v - 9.6, 0, 0), 2)
    service = _air_tug(AirPose(36.4, 39.2, 250, 0), (236, 236, 232))
    stairs = _air_stairs(AirPose(14.2, 48.6, 0, 0), 3.4)
    parked = _ap_baggage_train(AirPose(19.6, 51.4, -90, 0), 2)
    vehicles = [tug, tanker, belt, train, service, stairs, parked]
    gate_parts = _aph_plane(JET, gate, AP_LIVERY)
    run_parts = _aph_plane(JET, run, APH_LIVERY_B, True)
    light_parts = _aph_light_aircraft(light)

    _aph_runway(p)
    _aph_taxiway(p)
    _aph_apron(p, t)
    park = _aph_landside(p, t)
    _aph_stand(p, gate, t)

    outline = [AIR_SITE.at(u, v) for u, v in _air_hexagon(1.0)]
    roof = [(u, v, t.roof(u)) for u in _aph_steps(t.ua, t.ub, 8) for v in (t.v0 - 0.8, t.v1 + 0.5)]
    roof += [(t.ua, v, 0.0) for v in (t.v0, t.v1)] + [(t.ub, v, 0.0) for v in (t.v0, t.v1)]
    mast = [(tower[0] + du, tower[1] + dv, z) for du in (-2, 2) for dv in (-2, 2) for z in (0, 33)]
    shapes = [_air_thrown(roof), _air_thrown(hangar.outline()), _air_thrown(mast)]
    for groups in [gate_parts, run_parts, light_parts, *vehicles]:
        shapes += [panel.points for group in groups for panel in group]
    _air_cast(p, outline, shapes, 0.3)

    _aph_runway_lights(p, False)
    _aph_taxiway_lights(p, False)
    _aph_approach_lights(p)
    _air_tower(p, *tower)
    _ap_floodlight(p, 22.0, 53.0, 15.0)
    for group in sorted([stairs, parked], key=lambda g: -_ap_depth(g)):
        _ap_show_groups(p, group)
    _ap_terminal_walls(p, t)
    _ap_columns(p, t)
    _ap_link(p, t.u1, rot1[0] - 1.6, rot1[1])
    _ap_link(p, t.u1, rot2[0] - 1.6, rot2[1])
    _ap_roof(p, t)
    _air_hangar(p, hangar)
    _ap_show_groups(p, service)
    _ap_rotunda(p, *rot2)
    _ap_tunnel(p, (rot2[0], rot2[1], 4.4), cab2, False, 0.7)
    _aph_show(p, gate_parts)
    _air_show(p, _ap_fin_badge(gate))
    _ap_tunnel(p, (rot1[0], rot1[1], 4.4), cab1, True)
    _ap_rotunda(p, *rot1)
    for group in sorted([tug, tanker, belt, train], key=lambda g: -_ap_depth(g)):
        _ap_show_groups(p, group)
    _aph_hose(p, tanker_pose.at(-4.0, 0.6, 1.2), gate.at(4.0, 6.0, -1.4))
    for u, v, vest in (
        (gate.u + 5.6, gate.v - 7.4, (236, 200, 40)),
        (gate.u - 3.2, gate.v - 9.8, (240, 120, 40)),
        (gate.u - 16.4, gate.v + 1.6, (236, 200, 40)),
    ):
        _aph_crew(p, u, v, vest)
    _aph_landside_life(p, park, t, rng)
    for a in (APH_RUNWAY_LINKS[0][1] + 0.9, APH_RUNWAY_LINKS[1][0] - 0.9):
        _aph_hold_sign(p, a, APH_RUNWAY[2] - 1.0)
    _aph_show(p, light_parts)
    _aph_taxiway_lights(p, True)
    _aph_show(p, run_parts)
    _aph_runway_lights(p, True)
    _aph_papi(p, 12.0, APH_RUNWAY[3] + 1.4)
    _air_windsock(p, *_aph_uv(27.6, 11.0), 200)
    _aph_perimeter(p)
    return p.sprite()
