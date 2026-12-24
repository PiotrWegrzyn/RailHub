"""Ports, one for each of the six ways its water may lie (`port_60` faces it along the front of the other buildings), and the
quays that go along every side of its cell with water past it (`port_quay`) and round the corner between two (`port_corner`).

The old game let the water lie lower than the land. Here both lie level, so a port stands on a mole as high as that was: the
water at the foot of its walls, its ships afloat at their own depth."""

import math

import old_art as o

from railroads.ui.pixel.art import harbour, ports
from railroads.ui.pixel.art.lit_scene import UNSEEN, Scene

HIGH = -ports.WATER
YARD, EDGE, TAN30 = ports.YARD, ports.EDGE, ports.TAN30
KINDS = ("port", "big_port", "mega_port")
IN = 0.25
"""How far quays reach in under the yard."""


def _wall(s: Scene, a, b, paint) -> None:
    """A wall of the mole from `a` to `b`, looking to the right of the way there."""
    (u0, v0), (u1, v1) = a, b
    long = math.hypot(u1 - u0, v1 - v0)
    out = ((v1 - v0) / long, -(u1 - u0) / long, 0.0)
    s.face([(*a, -HIGH), (*b, -HIGH), (*b, 0.0), (*a, 0.0)], paint, out)


def _outline(s: Scene, points, paint) -> None:
    middle = [sum(p[k] for p in points) / len(points) for k in (0, 1)]
    for a, b in zip(points, [*points[1:], points[0]], strict=True):
        right = (b[1] - a[1]) * (a[0] - middle[0]) - (b[0] - a[0]) * (a[1] - middle[1])
        _wall(s, *((a, b) if right > 0 else (b, a)), paint)


def _lighting(kind: str, heading: int) -> None:
    scene = Scene()
    with scene.placed(z=HIGH):
        _, coping, wall = ports.QUAYS[kind]
        _outline(scene, ports._hexagon(YARD), wall)
        with scene.lying(), scene.shadeless():
            _rim(scene, ports._hexagon(YARD), coping)
        ports._BUILT[kind](scene, ports.SEEN[heading])
    ports.lit(scene, heading, heading in ports.MIRRORED)


def _rim(s: Scene, points, paint, wide: float = 0.6) -> None:
    """Long stones along the edge of an outline round the middle of the cell."""
    inner = [(u * (1 - wide / YARD), v * (1 - wide / YARD)) for u, v in points]
    for k, a in enumerate(points):
        n = (k + 1) % len(points)
        corners = [(*q, 0.03) for q in (a, points[n], inner[n], inner[k])]
        s.face(corners, paint, (0, 0, 1), (points[n][0] - a[0], points[n][1] - a[1], 0))


def _quay_ends() -> tuple[float, float]:
    """How far along its edge a quay runs either side of the middle, at the yard and at the water."""
    return (YARD - IN) * TAN30, (2 * YARD - EDGE) * TAN30


def _cut_off(s: Scene, far: float) -> None:
    """Leaves out what would stand past the ends of a quay, which was longer in the old game."""
    start = 0
    for k, count in enumerate(s.counts):
        past = [abs(v) for u, v, _ in s.corners[start : start + count] if u > EDGE - 0.9]
        if max(past, default=0.0) > far + 0.3:
            s.flags[k] |= UNSEEN
        start += count


def _quay(kind: str) -> object:
    paving, coping, wall = ports.QUAYS[kind]
    near, far = _quay_ends()
    s = Scene()
    with s.placed(z=HIGH):
        outer = EDGE - ports.COPING
        at_coping = near + (far - near) * (outer - YARD + IN) / (EDGE - YARD + IN)
        ports._ground(
            s,
            [(YARD - IN, -near), (outer, -at_coping), (outer, at_coping), (YARD - IN, near)],
            paving,
            0.012,
        )
        with s.lying(), s.shadeless():
            stones = [(outer, -at_coping), (EDGE, -far), (EDGE, far), (outer, at_coping)]
            s.face([(u, v, 0.02) for u, v in stones], coping, (0, 0, 1), (0, 1, 0))
        _wall(s, (EDGE, -far), (EDGE, far), wall)
        for side in (-1, 1):
            a, b = (YARD - IN, side * near), (EDGE, side * far)
            _wall(s, *((a, b) if side < 0 else (b, a)), wall)
        ports._moorings(s, kind)
    _cut_off(s, far)
    ports.lit(s, ports.SHOWN)
    return o._not_painted(None, None)


def _corner(kind: str) -> object:
    """What fills the gap between the quay across u and that along the next side the way headings grow."""
    paving, coping, wall = ports.QUAYS[kind]
    _, far = _quay_ends()
    s = Scene()
    with s.placed(z=HIGH):
        tip = (EDGE - 1.6, (EDGE - 1.6) * TAN30 + 0.9)
        points = [
            ((YARD - 0.6), (YARD - 0.6) * TAN30),
            (EDGE, far),
            (EDGE, EDGE * TAN30 - 1.8),
            ports._turned(EDGE, -(EDGE * TAN30 - 1.8), 60),
            ports._turned(EDGE, -far, 60),
        ]
        ports._ground(s, points, paving, 0.008)
        _wall(s, points[1], points[2], wall)
        _wall(s, points[2], points[3], wall)
        _wall(s, points[3], points[4], wall)
        with s.placed(*tip, 0.0):
            harbour.bollard(s)
        with s.placed((EDGE + 0.5), (EDGE + 0.5) * TAN30, 0.0):
            harbour.pile_cluster(s, 0.9, -HIGH)
        with s.lying(), s.shadeless():
            for a, b in ((points[1], points[2]), (points[2], points[3]), (points[3], points[4])):
                inner = [(u * (1 - 1.0 / EDGE), v * (1 - 1.0 / EDGE)) for u, v in (b, a)]
                s.face(
                    [(*q, 0.02) for q in (a, b, *inner)],
                    coping,
                    (0, 0, 1),
                    (b[0] - a[0], b[1] - a[1], 0),
                )
    ports.lit(s, ports.SHOWN)
    return o._not_painted(None, None)


ports._lighting = _lighting
for port in KINDS:
    o.registry.SPRITES[f"{port}_quay"] = lambda kind=port: _quay(kind)
    o.registry.SPRITES[f"{port}_corner"] = lambda kind=port: _corner(kind)
    o.TURNS_ON_MAP |= {f"{port}_quay", f"{port}_corner"}
    o.stands(f"{port}_quay", f"{port}_corner", turned=o.HEX_TURN)
    o.stands(*(f"{port}_{way}" for way in ports.PORT_HEADINGS), turned=o.HEX_TURN)
