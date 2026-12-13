"""What stands where track crosses a town's road, as lit models in metres
(railroads.ui.pixel.art.lit_scene), each age of the streets after a real crossing of its time: white
timber gates with red discs from about 1900, after the one at Scruton in Yorkshire; booms with a
curtain of hanging bars, wound up and down with a crank, from the 1930s, after the one at Náchod in
Bohemia; and half barriers with flashing lights under a St Andrew's cross from the 1970s, after one
in Toruń. A dirt track has only the cross.

One side of a crossing is built at a time: u runs along the road away from the track, with u = 0
where the road is closed, v to the right of it, z up. Who comes to the track keeps to their right,
so to -v, and what is tall stands on that side: signals stand on the other
(railroads.ui.pixel.signal_layer)."""

import itertools
import math
from collections.abc import Callable, Sequence
from functools import partial

from railroads.ui.pixel.art.crossing_names import hut_name, side_heading, side_name
from railroads.ui.pixel.art.layouts import HEX_TURN
from railroads.ui.pixel.art.lit_scene import Flat, Paint, Scene, Stuff, Vec
from railroads.ui.pixel.art.painter import Sprite
from railroads.ui.pixel.art.station_parts import (
    Sash,
    bench,
    door,
    pickets,
    walls,
    window,
)
from railroads.ui.pixel.art.street_life import modelled
from railroads.ui.pixel.art.street_parts import limb

WHITE = Paint((240, 237, 226))
RED = Paint((190, 40, 32))
BLACK = Paint((40, 40, 44))
IRON = Paint((54, 56, 62))
ZINC = Paint((176, 181, 184))
LAMP_RED = Paint((214, 40, 30))
LIT_RED = Paint((255, 84, 58))
DARK_GLASS = Paint((86, 24, 22))

# How far either side of the road's middle its carriageway is closed, up to the posts just behind
# the kerbs, and how far out the pavements end, in metres.
CLOSED = 4.62
WALK = 6.15
# How far the white fences beside the pavements reach.
FENCED = 7.9


def _round(u: float, v: float, z: float, radius: float, sides: int = 18) -> list[Vec]:
    """A disc standing across the road, its middle at (u, v, z)."""
    turns = [2 * math.pi * k / sides for k in range(sides)]
    return [(u, v + radius * math.cos(t), z + radius * math.sin(t)) for t in turns]


def _disc(
    s: Scene, u: float, v: float, z: float, radius: float, paint: Paint, thick: float
) -> None:
    """A round plate across the road, seen from both sides."""
    for at, way in ((u + thick / 2, 1.0), (u - thick / 2, -1.0)):
        s.face(_round(at, v, z, radius), paint, (way, 0, 0), (0, 1, 0))
    rim = _round(0.0, v, z, radius)
    for (_, a, b), (_, c, d) in zip(rim, [*rim[1:], rim[0]], strict=True):
        s.face(
            [(u - thick / 2, a, b), (u + thick / 2, a, b), (u + thick / 2, c, d)]
            + [(u - thick / 2, c, d)],
            paint.toned(0.86),
            (0, (a + c) / 2 - v, (b + d) / 2 - z),
        )


def _post(s: Scene, u: float, v: float, high: float, wide: float = 0.28) -> None:
    """A square white gatepost under a pointed cap."""
    half = wide / 2
    s.box((u - half, u + half), (v - half, v + half), (0.0, high), WHITE)
    out = half + 0.05
    s.box((u - out, u + out), (v - out, v + out), (high, high + 0.08), WHITE.toned(0.95))
    corners = [(u - out, v - out), (u + out, v - out), (u + out, v + out), (u - out, v + out)]
    for (a, b), (c, d) in zip(corners, [*corners[1:], corners[0]], strict=True):
        way = ((a + c) / 2 - u, (b + d) / 2 - v, 0.16)
        s.face([(a, b, high + 0.08), (c, d, high + 0.08), (u, v, high + 0.30)], WHITE, way)


# The white gates of about 1900.

LOW, HIGH = 0.34, 1.50


def _leaf(s: Scene, hinge: float, tip: float) -> None:
    """One leaf of a gate shut across the road from the post at v = `hinge` to its `tip`: a white
    frame in three bays, each braced, with iron rods between its rails, black straps on its hinges
    and corners, and a red disc in its middle that tells the road is closed."""
    long = tip - hinge
    way = math.copysign(1.0, long)
    low, high = LOW, HIGH
    bays = [hinge + long * k / 3 for k in range(4)]
    for z in (low, high - 0.16):
        s.box((-0.065, 0.065), tuple(sorted((hinge, tip))), (z, z + 0.16), WHITE)
    for k, v in enumerate(bays):
        wide = 0.10 if k in (0, 3) else 0.065
        at = v + way * (wide if k == 0 else -wide if k == 3 else 0.0)
        s.box((-0.06, 0.06), (at - wide, at + wide), (low + 0.16, high - 0.16), WHITE)
    for k in range(3):
        a, b = bays[k] + way * 0.08, bays[k + 1] - way * 0.08
        foot, head = (a, b) if k % 2 == 0 else (b, a)
        s.bar((0.0, foot, low + 0.14), (0.0, head, high - 0.14), 0.11, WHITE, 0.07)
    with s.thin():
        for z in (0.66, 0.84, 1.02, 1.20):
            s.box((-0.018, 0.018), tuple(sorted((hinge, tip))), (z, z + 0.036), WHITE.toned(0.92))
        for u, out in ((0.068, 1.0), (-0.068, -1.0)):
            for z in (low + 0.03, high - 0.13):
                for a, b in ((hinge, hinge + way * 0.62), (tip, tip - way * 0.34)):
                    strap = [(u, a, z), (u, b, z), (u, b, z + 0.10), (u, a, z + 0.10)]
                    s.face(strap, BLACK, (out, 0, 0))
    _disc(s, 0.0, (bays[1] + bays[2]) / 2, (low + high) / 2 + 0.02, 0.37, RED, 0.17)


def _gate_lamp(s: Scene, v: float, z: float) -> None:
    """The lamp on a gate, red to the road."""
    s.box((-0.10, 0.10), (v - 0.10, v + 0.10), (z, z + 0.26), BLACK)
    s.box((-0.07, 0.07), (v - 0.07, v + 0.07), (z + 0.26, z + 0.36), BLACK)
    _disc(s, 0.0, v, z + 0.14, 0.085, LIT_RED, 0.24)


def gates(s: Scene) -> None:
    """White gates shut across the road, two leaves meeting in its middle, with a small gate
    across each pavement, a picket fence on past it, and a lantern on the taller post."""
    for side in (-1.0, 1.0):
        _leaf(s, side * CLOSED, side * 0.03)
        _post(s, 0.0, side * (CLOSED + 0.16), 1.95 if side > 0 else 3.30, 0.30)
        with s.thin():
            pickets(s, (0.0, side * (CLOSED + 0.32)), (0.0, side * (WALK - 0.06)), 1.18, WHITE)
        _post(s, 0.0, side * WALK, 1.42, 0.20)
        pickets(s, (0.0, side * (WALK + 0.1)), (0.0, side * FENCED), 1.12, WHITE)
        _post(s, 0.0, side * FENCED, 1.30, 0.18)
    _gate_lamp(s, 0.0, HIGH)
    # The lantern hangs from an arm of the tall post, over the pavement.
    v = -(CLOSED + 0.16)
    s.box((-0.05, 0.05), (v - 0.95, v), (2.92, 3.02), WHITE)
    s.bar((0.0, v - 0.10, 2.50), (0.0, v - 0.62, 2.92), 0.07, WHITE)
    s.box((-0.12, 0.12), (v - 0.96, v - 0.72), (2.46, 2.80), Paint((250, 228, 156)))
    s.lathe([(2.80, 0.20), (2.90, 0.06)], BLACK, BLACK, (0.0, v - 0.84), 6)
    s.lathe([(2.40, 0.10), (2.46, 0.15)], BLACK, BLACK, (0.0, v - 0.84), 6)


# The booms of the 1930s to 60s.

# How high a boom lies when it is down, where it turns, how far its short end reaches back and how
# far out it rests on its fork; how wide each of its bands is.
BOOM_HIGH = 1.12
PIVOT = -5.02
TAIL = -6.35
FORK = 4.78
BAND = 0.80


def _banded(
    s: Scene, start: Vec, way: Vec, long: float, thick: Flat, band: float, first: int = 0
) -> None:
    """A round pole `long` metres from `start` along `way`, banded red and white, tapering from
    `thick[0]` to `thick[1]` out from its middle."""
    count = max(1, round(long / band))
    for k in range(count):
        a, b = k / count, (k + 1) / count
        ends = [tuple(p + w * long * t for p, w in zip(start, way, strict=True)) for t in (a, b)]
        out = [thick[0] + (thick[1] - thick[0]) * t for t in (a, b)]
        limb(s, ends, out, RED if (k + first) % 2 else WHITE, 8, ends=True)


def _curtain(s: Scene, start: float, stop: float, top: float, low: float) -> None:
    """What hangs under a boom: thin bars down to a rail of their own, red and white in turns of
    four."""
    count = round((stop - start) / 0.29)
    with s.thin():
        for k in range(count + 1):
            v = start + (stop - start) * k / count
            paint = RED if (k // 4) % 2 else WHITE
            s.box((-0.026, 0.026), (v - 0.026, v + 0.026), (low, top), paint)
        bands = round((stop - start) / (2 * BAND))
        for k in range(bands):
            a, b = (start + (stop - start) * (k + t) / bands for t in (0, 1))
            s.box((-0.034, 0.034), (a, b), (low - 0.035, low + 0.04), RED if k % 2 else WHITE)


def _pulley(s: Scene, u: float, v: float, z: float, radius: float) -> None:
    _disc(s, u, v, z, radius, IRON, 0.09)
    _disc(s, u, v, z, radius * 0.72, IRON.toned(1.5), 0.11)
    _disc(s, u, v, z, radius * 0.24, BLACK, 0.16)


def _stand(s: Scene) -> None:
    """The steel stand a boom turns on, with the wheels its wires run over."""
    s.box((-0.34, 0.34), (PIVOT - 0.32, PIVOT + 0.32), (0.0, 0.12), Paint((150, 146, 136)))
    for u in (-0.17, 0.17):
        s.box((u - 0.055, u + 0.055), (PIVOT - 0.12, PIVOT + 0.12), (0.12, 2.12), BLACK)
    s.box((-0.23, 0.23), (PIVOT - 0.13, PIVOT + 0.13), (2.12, 2.20), BLACK)
    _pulley(s, 0.30, PIVOT, BOOM_HIGH, 0.31)
    _pulley(s, 0.30, PIVOT + 0.02, 1.84, 0.23)


def _guard(s: Scene) -> None:
    """The red and white frame that keeps people off the weight at a boom's short end."""
    for u in (-0.52, 0.52):
        for z in (0.52, 0.98):
            _banded(s, (u, TAIL - 0.12, z), (0.0, 1.0, 0.0), 1.25, (0.04, 0.04), 0.42)
        for v in (TAIL - 0.12, PIVOT - 0.22):
            s.box((u - 0.04, u + 0.04), (v - 0.04, v + 0.04), (0.0, 1.02), RED)


def saltire(s: Scene, u: float, v: float, z: float, long: float = 1.55, wide: float = 0.23) -> None:
    """A St Andrew's cross facing who comes along the road to the track: two white arms, their
    ends red, its back bare metal."""
    slant = math.radians(33)
    for k, side in enumerate((-1.0, 1.0)):
        along = (math.cos(slant) * side, math.sin(slant))
        across = (-along[1], along[0])
        front = u + 0.03 * (k + 1)
        back = front - 0.028
        half, w = long / 2, wide / 2
        tip = half - 0.34
        for a, b, at, paint, way in (
            (-half, -tip, front, RED, 1.0),
            (-tip, tip, front, WHITE, 1.0),
            (tip, half, front, RED, 1.0),
            (-half, half, back, ZINC.toned(0.86), -1.0),
        ):
            corners = [
                (at, v + along[0] * p + across[0] * q, z + along[1] * p + across[1] * q)
                for p, q in ((a, -w), (b, -w), (b, w), (a, w))
            ]
            s.face(corners, paint, (way, 0, 0))


def _cross_post(s: Scene, u: float, v: float, high: float, paint: Paint = ZINC) -> None:
    s.post(u, v, (0.0, high), 0.055, paint, sides=8)


def booms(s: Scene) -> None:
    """A boom down across the whole road, red and white with its curtain of bars, resting on a
    fork on the far pavement, held up by two wires from its stand, with the weight at its short end
    behind a guard, and a St Andrew's cross beside it."""
    _stand(s)
    _guard(s)
    limb(
        s,
        ((0.0, TAIL + 0.10, BOOM_HIGH), (0.0, PIVOT + 0.42, BOOM_HIGH)),
        (0.085, 0.105),
        BLACK,
        8,
        ends=True,
    )
    s.box((-0.24, 0.24), (TAIL - 0.05, TAIL + 0.55), (0.82, 1.36), BLACK)
    start = PIVOT + 0.42
    _banded(s, (0.0, start, BOOM_HIGH), (0.0, 1.0, 0.0), FORK + 0.10 - start, (0.10, 0.068), BAND)
    _curtain(s, start + 0.12, FORK - 0.16, BOOM_HIGH - 0.06, 0.26)
    for reach in (2.3, 5.2):
        s.rope((0.0, PIVOT, 2.16), (0.0, start + reach, BOOM_HIGH + 0.08), 0.05, IRON)
    _banded(s, (0.0, FORK, 0.0), (0.0, 0.0, 1.0), 1.02, (0.06, 0.06), 0.34, 1)
    for side in (-0.13, 0.13):
        s.bar((0.0, FORK, 0.98), (side, FORK, 1.24), 0.05, BLACK)
    _cross_post(s, 1.15, -(WALK + 0.15), 3.05)
    saltire(s, 1.21, -(WALK + 0.15), 2.82)


# The half barriers of the 1970s on.

CABINET = -5.02
HALF_HIGH = 1.04


def _flashers(s: Scene, u: float, v: float, z: float) -> None:
    """Two red lamps side by side under their hoods, the left one lit."""
    s.box((u - 0.05, u + 0.05), (v - 0.52, v + 0.52), (z - 0.05, z + 0.05), ZINC)
    for side, glass in ((-0.40, DARK_GLASS), (0.40, LIT_RED)):
        _disc(s, u + 0.10, v + side, z, 0.31, BLACK, 0.10)
        s.face(_round(u + 0.16, v + side, z, 0.185), glass, (1, 0, 0), (0, 1, 0))
        ring = [2 * math.pi * k / 14 for k in range(-1, 9)]
        for a, b in itertools.pairwise(ring):
            rim = [(v + side + 0.21 * math.cos(t), z + 0.21 * math.sin(t)) for t in (a, b)]
            hood = [(u + 0.15, *rim[0]), (u + 0.15, *rim[1]), (u + 0.40, *rim[1])]
            s.face([*hood, (u + 0.40, *rim[0])], BLACK, (0, math.cos(a), math.sin(a)))


def halves(s: Scene) -> None:
    """A half barrier down across the near lane, worked by a motor in a grey cabinet, and before
    it a post banded red and white with two lamps, a St Andrew's cross and a bell."""
    s.box((-0.36, 0.36), (CABINET - 0.36, CABINET + 0.30), (0.0, 0.14), Paint((168, 164, 154)))
    s.box((-0.26, 0.26), (CABINET - 0.27, CABINET + 0.22), (0.14, 1.26), ZINC, ZINC.toned(1.12))
    s.box((-0.30, 0.30), (CABINET - 0.31, CABINET + 0.26), (1.26, 1.31), ZINC.toned(0.85))
    for u in (-0.33, 0.33):
        s.bar((u, CABINET + 0.1, HALF_HIGH), (u, CABINET - 1.10, HALF_HIGH), 0.10, BLACK, 0.16)
        s.box((u - 0.07, u + 0.07), (CABINET - 1.22, CABINET - 0.76), (0.80, 1.28), BLACK)
        s.bar((u, CABINET + 0.1, HALF_HIGH), (0.0, CABINET + 0.62, HALF_HIGH), 0.10, BLACK, 0.14)
    start = CABINET + 0.55
    _banded(s, (0.0, start, HALF_HIGH), (0.0, 1.0, 0.0), -0.30 - start, (0.10, 0.075), 0.66)
    s.box((-0.075, 0.075), (-0.50, -0.34), (HALF_HIGH + 0.06, HALF_HIGH + 0.24), LIT_RED)
    with s.lying(), s.shadeless():
        line = [(1.02, -3.98, 0.0), (1.02, -0.22, 0.0), (1.40, -0.22, 0.0), (1.40, -3.98, 0.0)]
        s.face(line, Paint((226, 224, 214)), (0, 0, 1))
    u, v = 0.95, -(WALK - 0.35)
    _banded(s, (u, v, 0.0), (0.0, 0.0, 1.0), 2.30, (0.075, 0.075), 0.46, 1)
    s.post(u, v, (2.30, 3.72), 0.055, ZINC, sides=8)
    _flashers(s, u, v, 2.48)
    saltire(s, u + 0.06, v, 3.20, 1.60, 0.24)
    s.lathe([(3.70, 0.06), (3.74, 0.17), (3.82, 0.20), (3.94, 0.12), (3.98, 0.0)], IRON, at=(u, v))


# A dirt track.


def cross(s: Scene) -> None:
    """A St Andrew's cross on a white post beside a dirt track, drawn a third bigger than it is, as
    it is all that tells the crossing there."""
    s.box((0.51, 0.69), (-4.09, -3.91), (0.0, 2.92), WHITE)
    saltire(s, 0.70, -4.0, 2.62, 1.95, 0.30)


# The keeper's hut, u along its front and v out from it to the viewer, as buildings stand.

SLATE = Paint((88, 92, 100), Stuff.SLATES)
OXIDE = Paint((136, 66, 48), Stuff.PLANKS, 0.20)
RENDER = Paint((186, 198, 182), Stuff.PLASTER)
PLINTH = Paint((122, 118, 110), Stuff.PLASTER)
FELT = Paint((74, 72, 74))
GREEN_DOOR = Paint((58, 88, 70), Stuff.BOARDS, 0.2)
NAVY = Paint((44, 52, 76))
SKIN = Paint((222, 178, 146))


def keeper(s: Scene) -> None:
    """The crossing keeper in a dark blue coat and a peaked cap, holding out a rolled red flag."""
    for side in (-0.1, 0.1):
        s.box((-0.08, 0.11), (side - 0.08, side + 0.08), (0.0, 0.84), NAVY.toned(0.8))
    s.box((-0.14, 0.16), (-0.22, 0.22), (0.72, 1.42), NAVY)
    s.box((0.165, 0.175), (-0.035, 0.035), (0.86, 1.34), Paint((214, 186, 96)))
    s.bar((0.0, -0.27, 1.34), (0.02, -0.30, 0.86), 0.12, NAVY.toned(0.9))
    s.bar((0.0, 0.27, 1.34), (0.34, 0.40, 1.16), 0.12, NAVY.toned(0.9))
    s.lathe([(1.42, 0.09), (1.50, 0.13), (1.64, 0.13), (1.70, 0.08)], SKIN, SKIN, sides=8)
    s.lathe([(1.62, 0.14), (1.68, 0.16), (1.77, 0.17)], NAVY, NAVY.toned(1.1), sides=10)
    s.box((0.08, 0.26), (-0.12, 0.12), (1.61, 1.64), BLACK)
    s.bar((0.36, 0.42, 1.16), (0.50, 0.46, 1.94), 0.05, Paint((150, 112, 72)))
    s.bar((0.40, 0.43, 1.40), (0.49, 0.46, 1.90), 0.15, RED)


def timber_hut(s: Scene) -> None:
    """A keeper's cabin of about 1900: boards in red oxide, white trimmings and a small slate roof
    with a stove pipe, a bench under its window."""
    u, v = (-1.45, 1.45), (-1.15, 1.15)
    front, end, *_ = walls(s, u, v)
    s.box((-1.50, 1.50), (-1.20, 1.20), (0.0, 0.20), Paint((128, 118, 106), Stuff.ASHLAR))
    s.box(u, v, (0.20, 2.30), OXIDE)
    for a in u:
        for b in v:
            s.box((a - 0.07, a + 0.07), (b - 0.07, b + 0.07), (0.20, 2.14), WHITE)
    look = Sash(WHITE, (2, 2), WHITE, 0.09, WHITE)
    door(front, 0.72, 0.20, 0.86, 1.90, GREEN_DOOR, look)
    window(front, 2.02, 1.02, 0.98, 0.92, look)
    window(end, 1.15, 1.02, 1.10, 0.92, look)
    s.gable(u, v, (2.30, 3.22), SLATE, OXIDE, 0.28, 0.24, 0.10)
    for a, way in ((-1.71, -1.0), (1.71, 1.0)):
        for side in (-1.0, 1.0):
            board = [(a, side * 1.43, 1.90), (a, 0.0, 3.04), (a, 0.0, 3.22), (a, side * 1.43, 2.08)]
            s.face(board, WHITE, (way, 0, 0))
    s.post(-0.75, -0.45, (2.4, 3.75), 0.085, BLACK, sides=8)
    s.lathe([(3.75, 0.17), (3.86, 0.03)], BLACK, at=(-0.75, -0.45), sides=8)
    with s.placed(0.60, 1.50):
        bench(s, 1.0)


def _crank(s: Scene) -> None:
    """The cast-iron winch the booms are wound with: two drums side by side, a crank on each."""
    s.box((-0.42, 0.42), (-0.30, 0.30), (0.0, 0.10), Paint((146, 142, 132)))
    for u in (-0.30, 0.30):
        s.bar((u, -0.22, 0.10), (u, 0.0, 1.12), 0.09, IRON)
        s.bar((u, 0.22, 0.10), (u, 0.0, 1.12), 0.09, IRON)
    with s.placed(0.0, 0.0, 0.0, 90.0):
        for side in (-0.15, 0.15):
            _pulley(s, side, 0.0, 0.86, 0.27)
    for side in (-1.0, 1.0):
        s.bar((side * 0.40, 0.0, 0.98), (side * 0.46, 0.26, 0.70), 0.06, RED)
        s.bar((side * 0.46, 0.26, 0.70), (side * 0.66, 0.26, 0.70), 0.05, BLACK)


def rendered_hut(s: Scene) -> None:
    """A keeper's post of the 1930s to 60s: pale rendered walls on a dark plinth under a flat roof
    running far out, a wide barred window to the road, a chimney, and before it the winch."""
    u, v = (-1.95, 1.95), (-1.40, 1.40)
    front, end, *_ = walls(s, u, v)
    s.box((-2.02, 2.02), (-1.47, 1.47), (0.0, 0.45), PLINTH)
    s.box(u, v, (0.45, 2.62), RENDER)
    look = Sash(WHITE, (3, 2), None, 0.0, Paint((150, 146, 136)))
    window(front, 1.28, 1.12, 1.62, 1.0, look)
    door(front, 3.08, 0.12, 0.90, 2.08, GREEN_DOOR, Sash(WHITE, casing=WHITE, casing_wide=0.07))
    window(end, 1.40, 1.12, 1.40, 1.0, look)
    s.box((-2.55, 2.55), (-1.95, 1.95), (2.62, 2.84), FELT.toned(1.25), FELT)
    s.box((-1.28, -0.82), (-0.78, -0.32), (2.84, 3.50), Paint((150, 84, 66), Stuff.BRICK))
    s.box((-1.34, -0.76), (-0.84, -0.26), (3.50, 3.62), Paint((170, 166, 156)))


def relay_cabinet(s: Scene) -> None:
    """The grey cabin that works an automatic crossing, of ribbed steel on a concrete slab."""
    s.box((-1.30, 1.30), (-0.95, 0.95), (0.0, 0.18), Paint((170, 166, 156), Stuff.CONCRETE))
    s.box((-1.10, 1.10), (-0.75, 0.75), (0.18, 2.30), Paint((172, 178, 176), Stuff.RIBBED))
    s.box((-1.22, 1.22), (-0.87, 0.87), (2.30, 2.44), Paint((118, 124, 126)))
    with s.thin():
        s.box((0.05, 0.85), (0.75, 0.79), (0.22, 2.16), Paint((146, 154, 154)))
        s.box((0.72, 0.78), (0.79, 0.83), (1.10, 1.24), BLACK)
        s.box((-0.85, -0.35), (0.75, 0.77), (1.50, 1.90), Paint((236, 200, 60)))


def _kept(hut: Callable[[Scene], None], folk: Sequence[tuple]) -> Callable[[Scene], None]:
    """A hut with what stands round it."""

    def build(s: Scene) -> None:
        hut(s)
        for thing, u, v, turn in folk:
            with s.placed(u, v, 0.0, turn):
                thing(s)

    return build


# What closes a road in each look of crossings, and the hut of each.
SIDES: dict[str, Callable[[Scene], None]] = {
    "gates": gates,
    "booms": booms,
    "halves": halves,
    "cross": cross,
}
HUTS: dict[str, Callable[[Scene], None]] = {
    "gates": _kept(timber_hut, [(keeper, -0.55, 2.35, 25.0)]),
    "booms": _kept(rendered_hut, [(_crank, 0.35, 2.75, 0.0), (keeper, -0.85, 2.85, 5.0)]),
    "halves": relay_cabinet,
}


CROSSINGS: dict[str, Callable[[], Sprite]] = {
    **{
        side_name(look, way): partial(modelled, build, side_heading(way))
        for look, build in SIDES.items()
        for way in range(6)
    },
    **{hut_name(look): partial(modelled, build, 45.0 + HEX_TURN) for look, build in HUTS.items()},
}
