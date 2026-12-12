"""What works taking half a cell are drawn with, in metres by the house (parts.METRE) round their
sprite's anchor, so they can lie on the upper or lower half of their cell as drawn and stand
turned on the right or left one (railroads.ui.pixel.art.layouts): the room their ground keeps
inside whichever way they lie, the order their parts are drawn in as they turn, and the parts of
their buildings, each modelled so it turns with them."""

import math
import random
from collections.abc import Callable, Sequence

import numpy as np

from railroads.sim.constructions import HALVES
from railroads.ui.building_spots import SLOT_RADIUS, TRACK_CLEARANCE
from railroads.ui.iso_camera import PIXEL_CELL_WIDTH
from railroads.ui.pixel.art import grounds
from railroads.ui.pixel.art.arms_and_rails import _cylinder, _face, _rod3
from railroads.ui.pixel.art.bakeries import _wheel
from railroads.ui.pixel.art.fences import FOOT_REACH
from railroads.ui.pixel.art.homes import (
    Face,
    Frame,
    Slope,
    Wall,
    _brickwork,
    _hall,
    _ledge,
    _pane,
    _rod,
    _roof_plane,
)
from railroads.ui.pixel.art.layouts import LAYOUT_TURNS
from railroads.ui.pixel.art.painter import RGB, Painter, ground_turn, shade
from railroads.ui.pixel.art.parts import METRE, SCALE

M = METRE

type Ground = tuple[float, float, float, float]
type Outline = Sequence[tuple[float, float]]


def _kept(shape: Outline, a: tuple[float, float], b: tuple[float, float], turn: int) -> list:
    """The part of `shape` on the side of the line from `a` to `b` that an outline turning
    `turn` way round keeps inside."""

    def side(q: tuple[float, float]) -> float:
        return turn * ((b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0]))

    out: list[tuple[float, float]] = []
    for q0, q1 in zip(shape, [*shape[1:], *shape[:1]], strict=True):
        s0, s1 = side(q0), side(q1)
        if s0 >= 0:
            out.append(q0)
        if (s0 >= 0) != (s1 >= 0):
            t = s0 / (s0 - s1)
            out.append((q0[0] + (q1[0] - q0[0]) * t, q0[1] + (q1[1] - q0[1]) * t))
    return out


def _ring(outline: Outline) -> tuple[list, int]:
    """The edges of `outline` and which way round it turns."""
    ring = list(zip(outline, [*outline[1:], outline[0]], strict=True))
    return ring, 1 if sum(a[0] * b[1] - b[0] * a[1] for a, b in ring) > 0 else -1


def _clipped(shape: Outline, edge: Outline, by: float = 0.0) -> list[tuple[float, float]]:
    """`shape` cut to the convex outline `edge`, its edges moved `by` metres in."""
    ring, turn = _ring(edge)
    out = list(shape)
    for a, b in ring:
        length = math.dist(a, b) or 1.0
        nu, nv = -turn * (b[1] - a[1]) / length * by, turn * (b[0] - a[0]) / length * by
        out = _kept(out, (a[0] + nu, a[1] + nv), (b[0] + nu, b[1] + nv), turn)
        if not out:
            break
    return out


def _half_room() -> list[tuple[float, float]]:
    """The ground (u, v) round its anchor a works taking half its cell may cover: what lies
    inside its half, out to its foot line (FOOT_REACH), on every half it lies or stands on, as
    the game stands it in the middle of its sixths (building_spots), turned as it is drawn for
    that way of lying (LAYOUT_TURNS). A works stands turned only beside track running between
    its halves, and there the game moves it TRACK_CLEARANCE from the track's middle
    (building_spots._clear_of_track), leaving it that much less room on its far side, where
    the game finds its foot by the left edges of its columns of pixels (scenery._feet): on the
    left of it, the side its v runs back from as it stands, a whole pixel less."""
    across = METRE * SCALE
    reach = PIXEL_CELL_WIDTH / 2 / math.cos(math.radians(30)) * FOOT_REACH
    room = [(-99.0, -99.0), (99.0, -99.0), (99.0, 99.0), (-99.0, 99.0)]
    for layout, halves in HALVES.items():
        turn = math.radians(LAYOUT_TURNS[layout])
        for sixths in halves:
            angles = np.radians(60 * np.array(sixths))
            spot_x = SLOT_RADIUS * PIXEL_CELL_WIDTH * float(np.cos(angles).mean())
            spot_y = SLOT_RADIUS * PIXEL_CELL_WIDTH * float(np.sin(angles).mean())
            if layout == "standing":
                out = TRACK_CLEARANCE * PIXEL_CELL_WIDTH / math.hypot(spot_x, spot_y)
                spot_x, spot_y = spot_x * max(out, 1.0), spot_y * max(out, 1.0)
                far = PIXEL_CELL_WIDTH / 2 * FOOT_REACH - math.hypot(spot_x, spot_y)
                back = -math.floor(far) / (math.sqrt(2) * across)
                room = _clipped(room, [(-99.0, back), (99.0, back), (99.0, 99.0), (-99.0, 99.0)])
            corners = []
            for k in range(4):
                a = math.radians(60 * sixths[0] - 30 + 60 * k)
                x, y = reach * math.cos(a) - spot_x, reach * math.sin(a) - spot_y
                x, y = (
                    x * math.cos(turn) + y * math.sin(turn),
                    -x * math.sin(turn) + y * math.cos(turn),
                )
                corners.append(((x + y) / 2 / across, (x - y) / 2 / across))
            room = _clipped(room, corners)
    return room


# The ground (u, v) round its anchor that a works taking half its cell covers at most, so its
# yards, sheds and carts stay on its own half however it lies: about 44 m along its lit wall and
# 22 m deep, its far corners cut.
HALF_ROOM = _half_room()


def in_depth(parts: Sequence[tuple[float, float, Callable[[], None]]]) -> None:
    """Draws `parts`, each standing round (u, v), from the back of the picture to its front as
    the model stands turned on the ground (turned_on_ground): unturned the parts furthest along
    v and least along u stand at the back, turned to stand upright those least along u."""
    turn = math.radians(ground_turn())
    sin, cos = math.sin(turn), math.cos(turn)
    for _, _, draw in sorted(parts, key=lambda q: (q[0] + q[1]) * sin + (q[0] - q[1]) * cos):
        draw()


def lay_yard(
    p: Painter,
    f: Frame,
    outline: Outline,
    surface: str,
    seed: int,
    fray: float = 0.6,
) -> None:
    """Lays `surface` over `outline` (u, v), cut to the half's room (HALF_ROOM) far enough in
    that its frayed edge and the tufts growing out of it stay on the half."""
    inside = _clipped(outline, HALF_ROOM, 2 * fray + 0.4)
    if len(inside) >= 3:
        grounds.lay_ground(p, f, inside, surface, fray=fray, seed=seed)


def site(height: float, below: float, width: float = 64) -> tuple[Painter, Frame]:
    """A painter for a works taking half its cell, `height` units tall with its anchor `below`
    units up from its foot, and the frame of its ground in metres round the anchor."""
    return Painter(width, height, (width / 2, height - below)), Frame(0, 0)


def brick_walls(
    p: Painter,
    f: Frame,
    block: Ground,
    high: float,
    brick: RGB,
    rng: random.Random,
    dressing: RGB,
    courses: tuple[float, ...] = (),
    plinth: float = 0.6,
) -> tuple[Face, Face]:
    """Walls of `brick` round `block` (u0, u1, v0, v1) up to `high`, coursed, on a darker
    plinth, with string courses of `dressing` at `courses` and under the eaves. Returns the lit
    and shaded walls."""
    u0, u1, v0, v1 = block
    lit, side = _hall(p, f, block, 0, high, brick, None)
    for face, length in ((lit, u1 - u0), (side, v1 - v0)):
        _brickwork(p, Wall(face, length, high), plinth, high, brick, rng)
        _pane(p, face, 0, length, 0, plinth, shade(brick, 0.72))
        for z in (*courses, high - 0.2):
            _pane(p, face, 0, length, z - 0.14, z + 0.12, dressing)
    return lit, side


def pilasters(
    p: Painter, face: Face, spots: Sequence[float], z0: float, z1: float, brick: RGB, wide=0.5
) -> None:
    """Brick pilasters standing a little proud of `face` at `spots` along it from `z0` to `z1`."""
    for s in spots:
        _pane(p, face, s - wide / 2, s + wide / 2, z0, z1, shade(brick, 0.9), o=0.08)
        _rod(p, face, (s + wide / 2, z0), (s + wide / 2, z1), 0.05, shade(brick, 0.7), 0.08)


def sawtooth(
    p: Painter,
    f: Frame,
    block: Ground,
    eave: float,
    rise: float,
    teeth: int,
    slate: RGB,
    glass: RGB,
    wall: RGB,
    coping: RGB,
    rng: random.Random,
) -> None:
    """A north-light roof over `block` from `eave` up `rise`: `teeth` ridges running back from
    its lit wall, each a slope of slate climbing along u and a steep face of glass dropping
    towards its shaded end, the lit wall rising in a saw of gables coped in `coping`."""
    u0, u1, v0, v1 = block
    w, deep = (u1 - u0) / teeth, v1 - v0
    peak = 0.72
    hi = eave + rise
    lit = Face(f, u0, v0, True)
    for k in range(teeth):
        a = u0 + k * w
        r, b = a + peak * w, a + w
        tops = ((0, peak * w), (deep, peak * w))
        slope = Slope((a, v0, eave), (0, 1), (1, 0), rise / (peak * w), deep, tops)
        _roof_plane(p, f, slope, slate, "slate", rng)
        _face(p, f, [(r, v0, hi), (r, v1, hi), (b, v1, eave), (b, v0, eave)], glass)
        mid = r + (b - r) * 0.42
        _face(
            p,
            f,
            [(r, v0, hi), (r, v1, hi), (mid, v1, hi - rise * 0.42), (mid, v0, hi - rise * 0.42)],
            shade(glass, 1.16),
        )
        for v in np.arange(v0 + 0.6, v1 - 0.3, 0.7):
            _rod3(p, f, (r, v, hi), (b, v, eave), 0.06, shade(slate, 0.7))
        _rod3(p, f, (r, v0, hi + 0.06), (r, v1, hi + 0.06), 0.18, shade(slate, 1.3))
        s0, sr, s1 = k * w, k * w + peak * w, (k + 1) * w
        p.polygon([lit.at(s0, eave), lit.at(sr, hi + 0.2), lit.at(s1, eave)], lit.tone(wall))
        _rod(p, lit, (s0 - 0.05, eave), (sr, hi + 0.25), 0.26, coping, 0.06)
        _rod(p, lit, (sr, hi + 0.25), (s1 + 0.05, eave), 0.26, coping, 0.06)
        _ledge(p, lit, sr - 0.2, sr + 0.2, hi - 0.4, 0.15, 0.1, coping)


def pyramid(
    p: Painter, f: Frame, block: Ground, z: float, rise: float, slate: RGB, edge: RGB
) -> tuple[float, float, float]:
    """A pyramid roof of `slate` on `block` from `z` up `rise`, its hips picked out in `edge`.
    Returns its apex."""
    u0, u1, v0, v1 = block
    apex = ((u0 + u1) / 2, (v0 + v1) / 2, z + rise)
    corners = [(u0, v0, z), (u1, v0, z), (u1, v1, z), (u0, v1, z)]
    for a, b in zip(corners, [*corners[1:], corners[0]], strict=True):
        _face(p, f, [a, b, apex], slate, 0.6)
    for a in corners[:3]:
        _rod3(p, f, a, apex, 0.12, edge)
    return apex


def stack(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    tall: float,
    brick: RGB,
    band: RGB,
    rng: random.Random,
    base: float = 1.0,
) -> tuple[float, float]:
    """A round brick chimney `tall` metres on (u, v): a square pedestal with a cap of `band`, a
    slender shaft tapering from `base` metres round, ringed with thin bands of `band` and
    blackening towards its corbelled crown, smoking. Returns where its mouth shows."""
    plinth = 3.2
    side = base + 0.45
    _hall(p, f, (u - side, u + side, v - side, v + side), 0, plinth, brick, shade(brick, 0.8))
    edge = side + 0.12
    _hall(p, f, (u - edge, u + edge, v - edge, v + edge), plinth - 0.3, plinth, band, band)
    crown = tall - 1.0
    tones = (1.0, 0.96, 0.9, 0.82, 0.7)
    top = base * 0.62

    def radius(z: float) -> float:
        return base + (top - base) * (z - plinth) / (crown - plinth)

    for k, tone in enumerate(tones):
        za = plinth + (crown - plinth) * k / len(tones)
        zb = plinth + (crown - plinth) * (k + 1) / len(tones)
        _cylinder(
            p, f, (u, v, za), (u, v, zb), radius(za), shade(brick, tone), r1=radius(zb), steps=12
        )
    for t in (0.3, 0.62, 0.86):
        z = plinth + (crown - plinth) * t
        _cylinder(
            p,
            f,
            (u, v, z),
            (u, v, z + 0.22),
            radius(z) + 0.04,
            shade(band, 0.92 - 0.2 * t),
            steps=12,
        )
    _cylinder(
        p,
        f,
        (u, v, crown - 0.5),
        (u, v, crown),
        top + 0.05,
        shade(brick, 0.62),
        r1=top + 0.3,
        steps=12,
    )
    _cylinder(
        p, f, (u, v, crown), (u, v, tall), top + 0.3, shade(brick, 0.55), steps=12, cap=(30, 26, 26)
    )
    x, y = f.at(u, v, tall)
    for dx, dy, r in ((0.3, -0.7, 0.8), (0.9, -1.9, 1.05), (1.8, -3.3, 1.3)):
        g = 214 + rng.randint(-6, 6)
        p.blob(
            x + (dx - r) * M,
            y + (dy - r * 0.8) * M,
            x + (dx + r) * M,
            y + (dy + r * 0.8) * M,
            (g, g, g + 4),
            210,
        )
    return x, y


def crates(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    rows: Sequence[int],
    wood: RGB,
    size: float = 1.1,
    base: float = 0.0,
) -> None:
    """Wooden crates stacked at (u, v) on `base`: `rows` of them along u from the bottom up, each
    one boarded and marked."""
    for level, count in enumerate(rows):
        for k in range(count):
            a = u + (k + level * 0.5) * (size + 0.1)
            z = base + level * size
            tone = shade(wood, 1.0 + 0.06 * ((k + level) % 3 - 1))
            lit, side = _hall(
                p, f, (a, a + size, v, v + size), z, z + size, tone, shade(tone, 1.12)
            )
            for face in (lit, side):
                _rod(
                    p,
                    face,
                    (0.08, z + size / 2),
                    (size - 0.08, z + size / 2),
                    0.05,
                    shade(tone, 0.7),
                )
                _rod(
                    p, face, (0.08, z + 0.1), (size - 0.08, z + size - 0.1), 0.05, shade(tone, 0.78)
                )


def planks(p: Painter, f: Frame, u: float, v: float, long: float, layers: int, wood: RGB) -> None:
    """Sawn planks stacked `long` metres along u at (u, v) in `layers` with sticks between them
    to let the air through."""
    z = 0.0
    for k in range(layers):
        _hall(
            p,
            f,
            (u, u + long, v, v + 1.4),
            z,
            z + 0.22,
            shade(wood, 1 - 0.04 * (k % 2)),
            shade(wood, 1.15),
        )
        z += 0.22
        for a in (0.4, long / 2, long - 0.6):
            _hall(
                p,
                f,
                (u + a, u + a + 0.12, v - 0.05, v + 1.45),
                z,
                z + 0.08,
                shade(wood, 0.7),
                shade(wood, 0.8),
            )
        z += 0.08


def girders(p: Painter, f: Frame, u: float, v: float, long: float, count: int, steel: RGB) -> None:
    """Rolled steel I-girders `long` metres along u laid side by side at (u, v) on two baulks."""
    for a in (0.6, long - 1.0):
        _hall(
            p,
            f,
            (u + a, u + a + 0.4, v - 0.2, v + count * 0.55 + 0.1),
            0,
            0.25,
            (110, 84, 60),
            (130, 100, 72),
        )
    for k in range(count):
        w = v + k * 0.55
        _hall(p, f, (u, u + long, w, w + 0.4), 0.25, 0.32, steel, shade(steel, 1.1))
        _hall(p, f, (u, u + long, w + 0.16, w + 0.24), 0.32, 0.72, shade(steel, 0.9), None)
        _hall(p, f, (u, u + long, w, w + 0.4), 0.72, 0.8, steel, shade(steel, 1.15))


SLEEPER: RGB = (92, 72, 56)
RAIL: RGB = (150, 152, 160)
WAGON_FRAME: RGB = (44, 42, 44)


def siding(p: Painter, f: Frame, v: float, u0: float, u1: float, seed: int = 3) -> None:
    """A standard-gauge siding along u at `v` from `u0` to a buffer stop at `u1`: two rails on
    timber sleepers in a bed of ballast."""
    grounds.lay_ground(
        p,
        f,
        [(u0, v - 1.6), (u1 + 0.8, v - 1.6), (u1 + 0.8, v + 1.6), (u0, v + 1.6)],
        "gravel",
        fray=0.3,
        seed=seed,
    )
    for u in np.arange(u0 + 0.35, u1, 0.72):
        _hall(p, f, (u - 0.13, u + 0.13, v - 1.25, v + 1.25), 0, 0.12, SLEEPER, shade(SLEEPER, 1.1))
    for dv in (-0.72, 0.72):
        _rod3(p, f, (u0, v + dv, 0.2), (u1, v + dv, 0.2), 0.12, RAIL)
    _hall(p, f, (u1, u1 + 0.5, v - 1.2, v + 1.2), 0, 1.0, SLEEPER, shade(SLEEPER, 1.12))
    for dv in (-0.72, 0.72):
        _cylinder(p, f, (u1 - 0.35, v + dv, 0.75), (u1, v + dv, 0.75), 0.17, (196, 60, 48), steps=8)


def _wagon_wheels(p: Painter, f: Frame, u: float, v: float, long: float, side: float) -> None:
    """The two wheels of a wagon `long` m along u on its side `side` m along v from (u, v)."""
    for du in (-long / 2 + 1.2, long / 2 - 1.2):
        _wheel(p, f, (u + du, v + side, 0.5), 0.48, (70, 66, 64))


def van(p: Painter, f: Frame, u: float, v: float, body: RGB, long: float = 5.6) -> None:
    """A four-wheeled covered goods van `long` m along u with its middle on (u, v) of a siding:
    a boarded body in `body` under a pale arched roof, its sliding door braced in white."""
    half = long / 2
    _wagon_wheels(p, f, u, v, long, 0.75)
    _hall(p, f, (u - half - 0.2, u + half + 0.2, v - 1.0, v + 1.0), 0.7, 1.05, WAGON_FRAME, None)
    lit, side = _hall(p, f, (u - half, u + half, v - 1.25, v + 1.25), 1.05, 3.2, body, None)
    for face, length in ((lit, long), (side, 2.5)):
        for s in np.arange(0.5, length, 0.5):
            _rod(p, face, (s, 1.1), (s, 3.15), 0.03, shade(body, 0.78))
    _pane(p, lit, half - 0.8, half + 0.8, 1.15, 3.0, shade(body, 0.92), o=0.04)
    for a, b in (((half - 0.8, 1.15), (half + 0.8, 3.0)), ((half - 0.8, 3.0), (half + 0.8, 1.15))):
        _rod(p, lit, a, b, 0.07, (232, 228, 214), 0.06)
    top = [f.at(u - half - 0.1, v - 1.35, 3.2), f.at(u + half + 0.1, v - 1.35, 3.2)]
    top += [f.at(u + half + 0.1, v + 1.35, 3.2), f.at(u - half - 0.1, v + 1.35, 3.2)]
    p.gable(tuple(top), 0.35 * M, (128, 124, 118), body)
    _wagon_wheels(p, f, u, v, long, -0.75)
    for du in (-half - 0.3, half + 0.3):
        for dv in (-0.7, 0.7):
            x, y = f.at(u + du, v + dv, 0.9)
            p.blob(x - 0.15 * M, y - 0.15 * M, x + 0.15 * M, y + 0.15 * M, (40, 38, 40))


def open_wagon(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    body: RGB,
    load: Callable[[float], None] | None = None,
    long: float = 5.6,
    sides: float = 1.0,
) -> None:
    """A four-wheeled open wagon `long` m along u with its middle on (u, v) of a siding: planked
    sides `sides` m high in `body` on a dark frame, carrying whatever `load` draws on its floor's
    height."""
    half = long / 2
    floor = 1.1
    _wagon_wheels(p, f, u, v, long, 0.75)
    _hall(p, f, (u - half - 0.2, u + half + 0.2, v - 1.0, v + 1.0), 0.7, floor, WAGON_FRAME, None)
    _face(
        p,
        f,
        [
            (u - half, v + 1.2, floor),
            (u + half, v + 1.2, floor),
            (u + half, v + 1.2, floor + sides),
            (u - half, v + 1.2, floor + sides),
        ],
        shade(body, 0.8),
    )
    _face(
        p,
        f,
        [
            (u - half, v - 1.2, floor),
            (u + half, v - 1.2, floor),
            (u + half, v + 1.2, floor),
            (u - half, v + 1.2, floor),
        ],
        shade(body, 0.7),
    )
    if load is not None:
        load(floor)
    lit, side = _hall(
        p, f, (u - half, u + half, v - 1.25, v + 1.25), floor, floor + sides, body, None
    )
    for face, length in ((lit, long), (side, 2.5)):
        _rod(p, face, (0, floor + sides / 2), (length, floor + sides / 2), 0.04, shade(body, 0.72))
        for s in (0.1, length / 2, length - 0.1):
            _rod(p, face, (s, floor), (s, floor + sides), 0.12, WAGON_FRAME)
    _wagon_wheels(p, f, u, v, long, -0.75)
    for du in (-half - 0.3, half + 0.3):
        for dv in (-0.7, 0.7):
            x, y = f.at(u + du, v + dv, 0.9)
            p.blob(x - 0.15 * M, y - 0.15 * M, x + 0.15 * M, y + 0.15 * M, (40, 38, 40))
