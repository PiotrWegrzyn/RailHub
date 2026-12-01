"""Aircraft works filling their whole cell, measured in metres by the house (parts.METRE) and
drawn as solid models: each surface is a facet in space, turned to the light and the eye."""

import itertools
import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace

from PIL import ImageChops

from railroads.ui.pixel.art import grounds
from railroads.ui.pixel.art.homes import Face, Frame, _ledge, _pane, _rod
from railroads.ui.pixel.art.painter import RGB, Painter, Point, Sprite, fineness, ground_turn, shade
from railroads.ui.pixel.art.parts import METRE, _bar

type P3 = tuple[float, float, float]

# The ground of an aircraft works in metres: `u` along the lit walls, `v` back along the shaded
# ones, with the middle of the cell at (22.5, 22.5).
AIR_SITE = Frame(-45 * METRE, 0)

# The way to the eye, and the half-way between it and the light, in (u, v, z).
EYE: P3 = (1.0, -1.0, 1.0)
GLINT: P3 = (0.096, -0.704, 0.704)


def _air_eye() -> P3:
    """The way to the eye as the models drawn now stand turned on the ground (turned_on_ground):
    EYE turned back by as much, so the facets in view of a turned model are the ones drawn."""
    turn = math.radians(ground_turn())
    if not turn:
        return EYE
    return (math.sin(turn) + math.cos(turn), math.sin(turn) - math.cos(turn), 1.0)


# How far a metre of height throws its shadow over the ground, along u and v.
AIR_THROW = (0.3, 0.55)

AIR_ALUMINIUM: RGB = (198, 204, 212)
AIR_LIVERY_WHITE: RGB = (242, 244, 247)
AIR_SKY_BLUE: RGB = (86, 156, 214)
AIR_DEEP_BLUE: RGB = (36, 82, 160)
AIR_TYRE: RGB = (34, 34, 38)
AIR_GLAZE: RGB = (44, 60, 82)
AIR_SHADE_INK: RGB = (22, 24, 34)


def _air_unit(a: P3) -> P3:
    """`a` scaled to a length of one."""
    n = math.sqrt(a[0] ** 2 + a[1] ** 2 + a[2] ** 2) or 1.0
    return a[0] / n, a[1] / n, a[2] / n


def _air_dot(a: P3, b: P3) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _air_normal(points: Sequence[P3]) -> P3:
    """Which way a flat facet through `points` faces (Newell's way, so any outline will do)."""
    nx = ny = nz = 0.0
    for (x0, y0, z0), (x1, y1, z1) in zip(points, [*points[1:], points[0]], strict=True):
        nx += (y0 - y1) * (z0 + z1)
        ny += (z0 - z1) * (x0 + x1)
        nz += (x0 - x1) * (y0 + y1)
    return _air_unit((nx, ny, nz))


def _air_middle(points: Sequence[P3]) -> P3:
    """The middle of `points`."""
    k = len(points)
    return (
        sum(q[0] for q in points) / k,
        sum(q[1] for q in points) / k,
        sum(q[2] for q in points) / k,
    )


def _air_mix(a: RGB, b: RGB, t: float) -> RGB:
    """The colour `t` of the way from `a` to `b`."""
    t = max(0.0, min(1.0, t))
    return (
        round(a[0] + (b[0] - a[0]) * t),
        round(a[1] + (b[1] - a[1]) * t),
        round(a[2] + (b[2] - a[2]) * t),
    )


def _air_lit(colour: RGB, n: P3, gloss: float = 0.0) -> RGB:
    """`colour` on a surface facing `n`: brightest facing up and to the lit side, a lit wall as
    the colour itself and a shaded wall darker by homes.SHADED, with a glint on polished metal."""
    k = 0.865 - 0.085 * n[0] - 0.135 * n[1] + 0.135 * n[2]
    tone = shade(colour, k)
    if gloss:
        tone = _air_mix(tone, (255, 255, 255), gloss * max(0.0, _air_dot(n, GLINT)) ** 18)
    return tone


@dataclass(frozen=True)
class Facet:
    """A flat facet in space, `points` in metres (u, v, z): seen only from the side away from
    `inside` when that is given, from both sides when it is not."""

    points: tuple[P3, ...]
    colour: RGB
    inside: P3 | None = None
    gloss: float = 0.0


def _air_facing(panel: Facet) -> P3 | None:
    """Which way `panel` faces the eye, or None when it turns its back on it."""
    n = _air_normal(panel.points)
    if panel.inside is not None:
        c = _air_middle(panel.points)
        if (
            _air_dot(n, (c[0] - panel.inside[0], c[1] - panel.inside[1], c[2] - panel.inside[2]))
            < 0
        ):
            n = (-n[0], -n[1], -n[2])
        return n if _air_dot(n, _air_eye()) > 0 else None
    return n if _air_dot(n, _air_eye()) >= 0 else (-n[0], -n[1], -n[2])


def _air_show(p: Painter, panels: Sequence[Facet], ordered: bool = True) -> None:
    """Draw the facets of `panels` that face the eye, the furthest first when `ordered`."""
    shown = []
    for k, panel in enumerate(panels):
        n = _air_facing(panel)
        if n is None:
            continue
        depth = _air_dot(_air_middle(panel.points), _air_eye()) if ordered else k
        shown.append((depth, k, panel, n))
    shown.sort(key=lambda item: (item[0], item[1]))
    for _, _, panel, n in shown:
        tone = _air_lit(panel.colour, n, panel.gloss)
        p.polygon([AIR_SITE.at(*q) for q in panel.points], tone, tone)


def _air_flat(p: Painter, points: Sequence[tuple[float, float]], colour: RGB, z: float = 0) -> None:
    """A patch of `colour` lying flat on the ground (or `z` above it) over `points` (u, v)."""
    p.polygon([AIR_SITE.at(u, v, z) for u, v in points], colour)


def _air_layer(p: Painter) -> Painter:
    """A clear canvas the size of `p`, drawn at the same place, to be laid over it."""
    k = fineness()
    return Painter(p.image.width / k, p.image.height / k, (p.anchor[0] / k, p.anchor[1] / k))


def _air_cast(
    p: Painter, ground: Sequence[Point], shapes: Sequence[Sequence[P3]], deep: float
) -> None:
    """The shadows `shapes` throw over the ground, `deep` dark, kept to the `ground` outline."""
    dark = _air_layer(p)
    for shape in shapes:
        dark.polygon(
            [AIR_SITE.at(u + z * AIR_THROW[0], v + z * AIR_THROW[1]) for u, v, z in shape],
            AIR_SHADE_INK,
        )
    keep = _air_layer(p)
    keep.polygon(list(ground), (255, 255, 255))
    alpha = ImageChops.multiply(dark.image.getchannel("A"), keep.image.getchannel("A"))
    dark.image.putalpha(alpha.point(lambda a: round(a * deep)))
    p.image.alpha_composite(dark.image)


def _air_clipped(points: Sequence[P3], keep: Callable[[P3], float]) -> list[P3]:
    """The part of a flat facet where `keep` is not below nought (keep is linear in space)."""
    out: list[P3] = []
    for a, b in zip(points, [*points[1:], points[0]], strict=True):
        ka, kb = keep(a), keep(b)
        if ka >= 0:
            out.append(a)
        if (ka >= 0) != (kb >= 0):
            t = ka / (ka - kb)
            out.append(
                (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)
            )
    return out


def _air_cut(panels: Sequence[Facet], keep: Callable[[P3], float]) -> list[Facet]:
    """The parts of `panels` on the side of a plane where `keep` is not below nought."""
    out = []
    for panel in panels:
        points = _air_clipped(panel.points, keep)
        if len(points) >= 3:
            out.append(replace(panel, points=tuple(points)))
    return out


# Aircraft ---------------------------------------------------------------------------------


@dataclass(frozen=True)
class AirPose:
    """Where an aircraft stands: its middle over (u, v), its nose turned `heading` degrees from
    the way u runs towards the way v runs, raised `pitch` degrees nose up, its body's axis
    `lift` metres over the ground at its middle."""

    u: float
    v: float
    heading: float
    lift: float
    pitch: float = 0.0

    def at(self, x: float, y: float, z: float) -> P3:
        """A point `x` metres forward of the middle, `y` to the left and `z` up from the axis."""
        p, h = math.radians(self.pitch), math.radians(self.heading)
        x, z = x * math.cos(p) - z * math.sin(p), x * math.sin(p) + z * math.cos(p)
        return (
            self.u + x * math.cos(h) - y * math.sin(h),
            self.v + x * math.sin(h) + y * math.cos(h),
            self.lift + z,
        )

    def side(self, y: float) -> float:
        """How much the side of the aircraft `y` points to (left 1, right -1) faces the eye."""
        h = math.radians(self.heading)
        return _air_dot((-math.sin(h) * y, math.cos(h) * y, 0.0), _air_eye())


@dataclass(frozen=True)
class Livery:
    crown: RGB = AIR_LIVERY_WHITE
    cheat: RGB = AIR_DEEP_BLUE
    belly: RGB = AIR_ALUMINIUM
    fin: RGB = AIR_SKY_BLUE
    wing: RGB = AIR_ALUMINIUM
    engine: RGB = AIR_ALUMINIUM
    gloss: float = 0.7


@dataclass(frozen=True)
class Airframe:
    """An aircraft's shape in metres."""

    length: float
    span: float
    girth: float
    nose: float
    tail: float
    wing_x: float
    root: float
    tip: float
    sweep: float
    wing_z: float
    dihedral: float
    thick: float
    engines: tuple[float, ...]
    jet: bool
    fin_high: float
    fin_root: float
    fin_tip: float
    fin_sweep: float
    tail_span: float
    tail_root: float
    tail_tip: float
    tail_sweep: float
    windows: tuple[float, float, float, float]
    taildragger: bool = False
    biplane: bool = False
    nacelle: float = 0.7
    prop: float = 1.6


BIPLANE = Airframe(
    length=7.6,
    span=9.6,
    girth=1.15,
    nose=0.12,
    tail=0.52,
    wing_x=1.2,
    root=1.55,
    tip=1.45,
    sweep=0.05,
    wing_z=-0.38,
    dihedral=0.12,
    thick=0.16,
    engines=(),
    jet=False,
    fin_high=1.2,
    fin_root=1.0,
    fin_tip=0.55,
    fin_sweep=0.5,
    tail_span=3.3,
    tail_root=0.9,
    tail_tip=0.6,
    tail_sweep=0.25,
    windows=(0.4, 1.0, 9.0, 0.0),
    taildragger=True,
    prop=1.25,
    biplane=True,
)

TURBOPROP = Airframe(
    length=26.0,
    span=28.6,
    girth=3.0,
    nose=0.12,
    tail=0.36,
    wing_x=2.4,
    root=4.8,
    tip=1.7,
    sweep=1.2,
    wing_z=-0.33,
    dihedral=1.0,
    thick=0.6,
    engines=(0.27, 0.52),
    jet=False,
    fin_high=4.4,
    fin_root=4.6,
    fin_tip=1.8,
    fin_sweep=2.9,
    tail_span=9.4,
    tail_root=2.6,
    tail_tip=1.2,
    tail_sweep=1.0,
    windows=(0.7, 1.25, -6.2, 7.2),
    nacelle=0.62,
    prop=1.5,
)

JET = Airframe(
    length=30.5,
    span=28.4,
    girth=3.76,
    nose=0.11,
    tail=0.3,
    wing_x=3.2,
    root=6.2,
    tip=1.6,
    sweep=6.0,
    wing_z=-0.32,
    dihedral=1.3,
    thick=0.7,
    engines=(0.34,),
    jet=True,
    fin_high=6.0,
    fin_root=6.4,
    fin_tip=2.2,
    fin_sweep=5.2,
    tail_span=11.0,
    tail_root=3.2,
    tail_tip=1.2,
    tail_sweep=3.2,
    windows=(0.26, 0.52, -9.6, 10.2),
    nacelle=0.86,
)

AIRLINER_1930 = Airframe(
    length=16.5,
    span=22.6,
    girth=2.0,
    nose=0.16,
    tail=0.42,
    wing_x=2.6,
    root=4.2,
    tip=1.6,
    sweep=1.2,
    wing_z=-0.45,
    dihedral=0.9,
    thick=0.55,
    engines=(0.3,),
    jet=False,
    fin_high=3.0,
    fin_root=2.8,
    fin_tip=1.2,
    fin_sweep=1.4,
    tail_span=7.6,
    tail_root=2.0,
    tail_tip=1.0,
    tail_sweep=0.6,
    windows=(0.6, 1.0, -2.6, 3.8),
    taildragger=True,
    nacelle=0.72,
    prop=1.55,
)


def _air_radius(a: Airframe, s: float) -> tuple[float, float]:
    """The fuselage's half girth and how far its axis rises at `s` of the way from tail to nose:
    a rounded nose, and a tail cone swept up underneath so its top runs on straight."""
    r = a.girth / 2
    if s > 1 - a.nose:
        t = (s - (1 - a.nose)) / a.nose
        return r * math.sqrt(max(0.0, 1 - t**2.2)), -0.18 * r * t**2
    if s < a.tail:
        t = (a.tail - s) / a.tail
        k = r * (1 - 0.8 * t**1.25)
        return k, r - k
    return r, 0.0


AIR_SIDES = 20


def _air_fuselage(a: Airframe, pose: AirPose, livery: Livery) -> list[Facet]:
    """The fuselage as rings of facets from tail to nose, white over its windows, a cheatline
    along them and bare polished metal underneath."""
    stations = [0.0, 0.04, 0.09, 0.15, 0.22, 0.3, 0.38, 0.46]
    stations += [0.46 + k * (0.84 - 0.46) / 5 for k in range(1, 6)]
    stations += [1 - a.nose * t for t in (0.7, 0.45, 0.25, 0.1, 0.0)]
    stations = sorted(set(stations))
    rings = []
    for s in stations:
        r, zc = _air_radius(a, s)
        x = (s - 0.5) * a.length
        ring = []
        for j in range(AIR_SIDES):
            turn = 2 * math.pi * j / AIR_SIDES
            ring.append(pose.at(x, r * math.sin(turn), zc + r * math.cos(turn)))
        rings.append((ring, pose.at(x, 0, zc)))
    panels = []
    for (back, axis0), (front, axis1) in itertools.pairwise(rings):
        inside = ((axis0[0] + axis1[0]) / 2, (axis0[1] + axis1[1]) / 2, (axis0[2] + axis1[2]) / 2)
        for j in range(AIR_SIDES):
            k = (j + 1) % AIR_SIDES
            angle = abs(math.degrees(2 * math.pi * (j + 0.5) / AIR_SIDES) - 180)
            angle = 180 - angle
            if angle < 96:
                colour = livery.crown
            elif angle < 116:
                colour = livery.cheat
            else:
                colour = livery.belly
            panels.append(
                Facet((back[j], back[k], front[k], front[j]), colour, inside, livery.gloss)
            )
    return panels


def _air_skin(a: Airframe, pose: AirPose, x: float, turn: float, out: float = 1.012) -> P3:
    """A point on the fuselage's skin `x` metres forward of its middle, `turn` degrees round
    from its top towards the left."""
    s = x / a.length + 0.5
    r, zc = _air_radius(a, s)
    t = math.radians(turn)
    return pose.at(x, r * out * math.sin(t), zc + r * out * math.cos(t))


def _air_cabin(a: Airframe, pose: AirPose) -> list[Facet]:
    """The cabin windows along both sides and the cockpit's glazing round the nose."""
    wide, step, first, last = a.windows
    panels = []
    for side in (1, -1):
        x = first
        while x <= last + 1e-6:
            corners = [
                (x - wide / 2, 62),
                (x + wide / 2, 62),
                (x + wide / 2, 88),
                (x - wide / 2, 88),
            ]
            points = tuple(_air_skin(a, pose, cx, side * turn) for cx, turn in corners)
            inside = pose.at(x, 0, 0)
            panels.append(Facet(points, AIR_GLAZE, inside, 0.9))
            x += step
    nose = (0.5 - a.nose) * a.length
    n = a.nose * a.length
    for f0, f1, t0, t1 in (
        (0.34, 0.52, -74, -44),
        (0.44, 0.56, -38, -4),
        (0.44, 0.56, 4, 38),
        (0.34, 0.52, 44, 74),
    ):
        x0, x1 = nose + n * f0, nose + n * f1
        corners = [(x0, t0), (x0, t1), (x1, t1 * 0.92), (x1, t0 * 0.92)]
        points = tuple(_air_skin(a, pose, cx, turn, 1.02) for cx, turn in corners)
        panels.append(Facet(points, AIR_GLAZE, pose.at(x0, 0, 0), 1.0))
    return panels


def _air_slab(
    root: tuple[P3, P3], tip: tuple[P3, P3], thick: tuple[float, float], colour: RGB, gloss: float
) -> list[Facet]:
    """A flat wing-like slab from its `root` edge (leading, trailing) to its `tip` edge,
    `thick` deep at each, its faces shown from outside."""
    (lr, tr), (lt, tt) = root, tip
    hr, ht = thick[0] / 2, thick[1] / 2

    def up(q: P3, h: float) -> P3:
        return q[0], q[1], q[2] + h

    top = (up(lr, hr), up(lt, ht), up(tt, ht), up(tr, hr))
    bottom = (up(lr, -hr), up(lt, -ht), up(tt, -ht), up(tr, -hr))
    inside = _air_middle([*top, *bottom])
    faces = [
        top,
        bottom,
        (top[0], top[1], bottom[1], bottom[0]),
        (top[3], top[2], bottom[2], bottom[3]),
        (top[1], top[2], bottom[2], bottom[1]),
        (top[0], top[3], bottom[3], bottom[0]),
    ]
    return [Facet(face, colour, inside, gloss) for face in faces]


def _air_wing(a: Airframe, pose: AirPose, side: int, livery: Livery) -> list[Facet]:
    """One wing, from where it meets the fuselage out to its tip, with a line where its flaps
    and aileron hinge."""
    r = a.girth / 2
    z = a.wing_z * a.girth
    y0 = math.sqrt(max(0.0, r**2 - z**2)) * 0.96
    half = a.span / 2
    lead = a.wing_x
    root = (pose.at(lead, side * y0, z), pose.at(lead - a.root, side * y0, z))
    tz = z + a.dihedral
    tip = (
        pose.at(lead - a.sweep, side * half, tz),
        pose.at(lead - a.sweep - a.tip, side * half, tz),
    )
    panels = _air_slab(
        root, tip, (a.thick, a.thick * a.tip / a.root), livery.wing, livery.gloss * 0.6
    )
    for f0, f1, colour in (
        (0.08, 0.55, shade(livery.wing, 0.86)),
        (0.58, 0.95, shade(livery.wing, 0.92)),
    ):
        flap = []
        for f, chord in ((f0, 0.0), (f1, 0.0), (f1, 0.24), (f0, 0.24)):
            y = y0 + (half - y0) * f
            c = a.root + (a.tip - a.root) * f
            x = lead - a.sweep * f - c + c * chord
            flap.append(
                pose.at(x, side * y, z + a.dihedral * f + a.thick * (1 - 0.6 * f) / 2 + 0.02)
            )
        panels.append(
            Facet(
                tuple(flap),
                colour,
                pose.at(lead - a.root / 2, side * y0, z - 1),
                livery.gloss * 0.6,
            )
        )
    return panels


def _air_wing_at(a: Airframe, y: float) -> tuple[float, float, float]:
    """The leading edge, chord and height of the wing `y` metres out from the middle."""
    r = a.girth / 2
    z = a.wing_z * a.girth
    y0 = math.sqrt(max(0.0, r**2 - z**2)) * 0.96
    f = max(0.0, (abs(y) - y0) / (a.span / 2 - y0))
    return a.wing_x - a.sweep * f, a.root + (a.tip - a.root) * f, z + a.dihedral * f


def _air_tube(
    pose: AirPose,
    x0: float,
    x1: float,
    y: float,
    z: float,
    profile: Sequence[tuple[float, float]],
    colour: RGB,
    gloss: float,
    sides: int = 12,
) -> list[Facet]:
    """A round body along the aircraft's axis at (y, z) from `x0` back to `x1` forward, its
    radius at each fraction of the way given by `profile` (fraction, radius)."""
    rings = []
    for f, r in profile:
        x = x0 + (x1 - x0) * f
        ring = [
            pose.at(
                x,
                y + r * math.sin(2 * math.pi * j / sides),
                z + r * math.cos(2 * math.pi * j / sides),
            )
            for j in range(sides)
        ]
        rings.append((ring, pose.at(x, y, z)))
    panels = []
    for (back, a0), (front, a1) in itertools.pairwise(rings):
        inside = _air_middle([a0, a1])
        for j in range(sides):
            k = (j + 1) % sides
            panels.append(Facet((back[j], back[k], front[k], front[j]), colour, inside, gloss))
    return panels


def _air_disc(
    pose: AirPose, x: float, y: float, z: float, r: float, colour: RGB, sides: int = 14
) -> Facet:
    """A flat round disc across the aircraft's axis at (x, y, z)."""
    points = tuple(
        pose.at(
            x, y + r * math.sin(2 * math.pi * j / sides), z + r * math.cos(2 * math.pi * j / sides)
        )
        for j in range(sides)
    )
    return Facet(points, colour)


def _air_wheel(pose: AirPose, x: float, y: float, r: float) -> list[Facet]:
    """A tyre standing on the ground below (x, y) of the aircraft, its hub showing."""
    ground = pose.at(x, y, 0)
    ground = (ground[0], ground[1], 0.0)
    h = math.radians(pose.heading)
    ax, av = math.cos(h), math.sin(h)

    def rim(rr: float, sides: int = 14) -> tuple[P3, ...]:
        return tuple(
            (
                ground[0] + ax * rr * math.cos(2 * math.pi * j / sides),
                ground[1] + av * rr * math.cos(2 * math.pi * j / sides),
                r + rr * math.sin(2 * math.pi * j / sides),
            )
            for j in range(sides)
        )

    return [Facet(rim(r), AIR_TYRE), Facet(rim(r * 0.45), (150, 152, 158))]


def _air_strut(pose: AirPose, top: P3, foot: P3, wide: float = 0.14) -> Facet:
    """A thin leg from `top` down to `foot` (aircraft coordinates), seen from either side."""
    a, b = pose.at(*top), pose.at(*foot)
    h = math.radians(pose.heading)
    dx, dv = math.cos(h) * wide, math.sin(h) * wide
    return Facet(
        (
            (a[0] - dx, a[1] - dv, a[2]),
            (a[0] + dx, a[1] + dv, a[2]),
            (b[0] + dx, b[1] + dv, b[2]),
            (b[0] - dx, b[1] - dv, b[2]),
        ),
        (70, 72, 78),
    )


def _air_propeller(
    pose: AirPose, x: float, y: float, z: float, r: float, turn: float
) -> list[Facet]:
    """A three-bladed propeller at (x, y, z): black blades with yellow tips round a spinner."""
    panels = []
    for k in range(3):
        a = math.radians(turn + 120 * k)
        ca, sa = math.cos(a), math.sin(a)
        w0, w1 = 0.13, 0.09

        def at(d: float, w: float, ca: float = ca, sa: float = sa) -> P3:
            return pose.at(x, y + d * sa + w * ca, z + d * ca - w * sa)

        panels.append(
            Facet((at(0.2, -w0), at(0.2, w0), at(r * 0.84, w1), at(r * 0.84, -w1)), (40, 40, 44))
        )
        panels.append(
            Facet(
                (at(r * 0.84, -w1), at(r * 0.84, w1), at(r, w1 * 0.7), at(r, -w1 * 0.7)),
                (236, 196, 50),
            )
        )
    return panels


def _air_aircraft(
    p: Painter,
    a: Airframe,
    pose: AirPose,
    livery: Livery,
    keep: Callable[[P3], float] | None = None,
) -> None:
    """Draw an aircraft standing at `pose`, only the part where `keep` is not below nought if
    that is given (as an aircraft half out of a hangar's door)."""
    for group in _air_airframe_parts(a, pose, livery):
        _air_show(p, group if keep is None else _air_cut(group, keep))


def _air_airframe_parts(a: Airframe, pose: AirPose, livery: Livery) -> list[list[Facet]]:
    """The aircraft's parts as groups of facets in the order they are drawn: the gear, the far
    wing and tailplane, the fuselage, the fin, then the near wing and tailplane."""
    near = 1 if pose.side(1) > 0 else -1
    gear: list[Facet] = []
    r = a.girth / 2
    tail_x = -a.length / 2
    for side in (-near, near):
        y = a.span / 2 * a.engines[0] if a.engines and not a.jet else r * 1.35
        lead, chord, z = _air_wing_at(a, y)
        x = lead - chord * 0.3
        wheel = 0.5 if not a.jet else 0.55
        foot_z = -pose.lift + wheel
        gear.append(_air_strut(pose, (x, side * y, z), (x, side * y, foot_z)))
        gear += _air_wheel(pose, x, side * y, wheel)
    if a.taildragger:
        x = tail_x + 0.9
        gear += _air_wheel(pose, x, 0, 0.22)
    else:
        x = a.length / 2 - a.length * a.nose * 1.6
        gear.append(_air_strut(pose, (x, 0, -r * 0.8), (x, 0, -pose.lift + 0.4)))
        gear += _air_wheel(pose, x, 0, 0.4)
    groups: list[list[Facet]] = [gear]

    def wing_side(side: int) -> list[list[Facet]]:
        engines = [
            part for f in a.engines for part in _air_engine(a, pose, side * a.span / 2 * f, livery)
        ]
        wing = _air_wing(a, pose, side, livery)
        if a.jet:
            return [_air_tail(a, pose, side, livery), *engines, wing]
        return [_air_tail(a, pose, side, livery), wing, *engines]

    groups += wing_side(-near)
    groups.append(_air_fuselage(a, pose, livery))
    groups.append(_air_cabin(a, pose))
    groups.append(_air_fin(a, pose, livery))
    if a.biplane:
        groups += _air_radial(a, pose, livery)
    groups += wing_side(near)
    if a.biplane:
        groups += _air_upper_wing(a, pose, livery)
    return groups


def _air_radial(a: Airframe, pose: AirPose, livery: Livery) -> list[list[Facet]]:
    """A radial engine in a short cowling at the nose with a two-bladed wooden propeller."""
    nose = a.length / 2
    r = a.girth / 2 * 1.05
    cowl = _air_tube(
        pose,
        nose - 0.75,
        nose - 0.05,
        0,
        -0.05,
        ((0, r * 0.95), (0.5, r), (1, r * 0.92)),
        livery.engine,
        livery.gloss,
    )
    face = [_air_disc(pose, nose - 0.04, 0, -0.05, r * 0.86, (48, 48, 52))]
    for k in range(9):
        t = 2 * math.pi * k / 9
        face.append(
            _air_disc(
                pose,
                nose - 0.02,
                r * 0.6 * math.sin(t),
                -0.05 + r * 0.6 * math.cos(t),
                0.11,
                (120, 120, 124),
                6,
            )
        )
    blades = []
    for k in range(2):
        t = math.radians(35 + 180 * k)
        ct, st = math.cos(t), math.sin(t)

        def at(d: float, w: float, ct: float = ct, st: float = st) -> P3:
            return pose.at(nose + 0.05, d * st + w * ct, -0.05 + d * ct - w * st)

        blades.append(
            Facet((at(0.1, -0.1), at(0.1, 0.1), at(a.prop, 0.07), at(a.prop, -0.07)), (122, 82, 50))
        )
    hub = _air_tube(pose, nose, nose + 0.3, 0, -0.05, ((0, 0.16), (1, 0.03)), (70, 72, 76), 0.4, 8)
    return [cowl, face, hub + blades]


def _air_upper_wing(a: Airframe, pose: AirPose, livery: Livery) -> list[list[Facet]]:
    """A biplane's top wing on struts over the fuselage, a little ahead of the lower one, braced
    by N-struts out on each side and wires."""
    half = a.span / 2 * 1.04
    lead = a.wing_x + 0.35
    z = a.girth / 2 + 0.75
    root = (pose.at(lead, half, z), pose.at(lead - a.root, half, z))
    tip = (pose.at(lead, -half, z), pose.at(lead - a.root, -half, z))
    struts = []
    for side in (1, -1):
        y = side * half * 0.62
        lz = _air_wing_at(a, y)[2]
        for dx in (0.15, a.root - 0.35):
            struts.append(
                _air_strut(pose, (lead - dx + 0.25, y, z), (lead - dx - 0.1, y, lz), 0.05)
            )
        struts.append(_air_strut(pose, (lead - 0.3, y, z), (lead - a.root + 0.3, y, lz), 0.03))
        for dx in (0.3, a.root - 0.4):
            struts.append(
                _air_strut(
                    pose,
                    (lead - dx, side * 0.35, z),
                    (lead - dx - 0.2, side * 0.3, a.girth / 2 - 0.05),
                    0.05,
                )
            )
    wing = _air_slab(root, tip, (a.thick, a.thick), livery.wing, livery.gloss * 0.6)
    roundel = []
    for side in (1, -1):
        y = side * half * 0.78
        for r, colour in ((0.55, AIR_DEEP_BLUE), (0.36, AIR_LIVERY_WHITE), (0.17, AIR_SKY_BLUE)):
            ring = tuple(
                pose.at(
                    lead - a.root / 2 + r * math.cos(2 * math.pi * k / 12),
                    y + r * math.sin(2 * math.pi * k / 12),
                    z + a.thick / 2 + 0.02,
                )
                for k in range(12)
            )
            roundel.append(Facet(ring, colour, pose.at(lead - a.root / 2, y, z - 1)))
    return [struts, wing, roundel]


def _air_engine(a: Airframe, pose: AirPose, y: float, livery: Livery) -> list[list[Facet]]:
    """The engine `y` metres out along the wing: a jet in its pod hung under the wing on a
    pylon, or a propeller engine in a nacelle over it with its spinner and blades."""
    lead, chord, z = _air_wing_at(a, y)
    n = a.nacelle
    if a.jet:
        zc = z - n * 1.5
        front, back = lead + n * 2.2, lead - n * 2.0
        pod = _air_tube(
            pose,
            back,
            front,
            y,
            zc,
            ((0, n * 0.6), (0.25, n * 0.95), (0.7, n), (0.95, n * 0.98), (1, n * 0.9)),
            livery.engine,
            livery.gloss,
        )
        intake = [_air_disc(pose, front + 0.01, y, zc, n * 0.82, (38, 40, 46))]
        pylon = _air_slab(
            (pose.at(lead - 0.2, y, z), pose.at(lead - chord * 0.7, y, z)),
            (pose.at(front - n, y, zc + n * 0.6), pose.at(back + n * 0.4, y, zc + n * 0.6)),
            (0.2, 0.2),
            livery.engine,
            0.2,
        )
        return [pylon, pod + intake]
    zc = z + a.thick * 0.15
    front, back = lead + n * 1.9, lead - chord * 0.75
    body = _air_tube(
        pose,
        back,
        front,
        y,
        zc,
        ((0, n * 0.25), (0.35, n * 0.95), (0.8, n), (0.93, n * 0.96), (1, n * 0.78)),
        livery.engine,
        livery.gloss,
    )
    spinner = _air_tube(
        pose, front, front + 0.45, y, zc, ((0, 0.26), (0.6, 0.18), (1, 0.02)), (60, 62, 66), 0.4, 8
    )
    cowl = [_air_disc(pose, front + 0.005, y, zc, n * 0.78, (52, 54, 60))]
    blades = _air_propeller(pose, front + 0.12, y, zc, a.prop, 20 + 37 * y)
    return [body, cowl + spinner, blades]


def _air_tail(a: Airframe, pose: AirPose, side: int, livery: Livery) -> list[Facet]:
    """One half of the tailplane, out from the tail cone on the `side` given."""
    x = -a.length / 2 + a.tail_root + 0.4
    s = (x / a.length) + 0.5
    r, zc = _air_radius(a, s)
    half = a.tail_span / 2
    root = (pose.at(x, side * r * 0.8, zc), pose.at(x - a.tail_root, side * r * 0.8, zc))
    tip = (
        pose.at(x - a.tail_sweep, side * half, zc + 0.1),
        pose.at(x - a.tail_sweep - a.tail_tip, side * half, zc + 0.1),
    )
    return _air_slab(root, tip, (0.3, 0.15), livery.wing, livery.gloss * 0.6)


def _air_fin(a: Airframe, pose: AirPose, livery: Livery) -> list[Facet]:
    """The fin standing on the tail cone, swept back, in the livery's colour."""
    x = -a.length / 2 + a.fin_root + 0.2
    s = (x / a.length) + 0.5
    r, zc = _air_radius(a, s)
    base = zc + r * 0.9
    root = (pose.at(x, 0, base), pose.at(x - a.fin_root, 0, base))
    top = base + a.fin_high
    tip = (pose.at(x - a.fin_sweep, 0, top), pose.at(x - a.fin_sweep - a.fin_tip, 0, top))
    h = math.radians(pose.heading)
    out = (-math.sin(h), math.cos(h))

    def wide(q: P3, w: float) -> P3:
        return q[0] + out[0] * w, q[1] + out[1] * w, q[2]

    w = 0.14
    left = (wide(root[0], w), wide(tip[0], w * 0.6), wide(tip[1], w * 0.6), wide(root[1], w))
    right = (wide(root[0], -w), wide(tip[0], -w * 0.6), wide(tip[1], -w * 0.6), wide(root[1], -w))
    inside = _air_middle([*left, *right])
    faces = [
        left,
        right,
        (left[0], left[1], right[1], right[0]),
        (left[1], left[2], right[2], right[1]),
        (left[2], left[3], right[3], right[2]),
    ]
    return [Facet(face, livery.fin, inside, livery.gloss * 0.5) for face in faces]


# Ground -----------------------------------------------------------------------------------

# How far the ground of an aircraft works reaches either way from the middle of its cell, in
# painter units: 27.6 art pixels across at SCALE, inside the road round the cell.
AIR_PLATE_HALF = 33.0
# How far out anything on the ground of the works may reach, a share of the plate's size: the
# game's foot line inside its fence (railroads.ui.pixel.scenery.FOOT_REACH), less a little room.
# Taxiways, runways and shadows are kept inside it.
AIR_FOOT_K = 0.925
AIR_YARD_K = AIR_FOOT_K

AIR_TYRE_MARK: RGB = (58, 58, 60)
AIR_LINE_YELLOW: RGB = (232, 192, 56)
AIR_LINE_WHITE: RGB = (238, 238, 232)


def _air_hexagon(k: float = 1.0) -> list[tuple[float, float]]:
    """The corners (u, v) of the hexagonal ground of the works, `k` times its full size."""
    half = AIR_PLATE_HALF * k
    top = half / math.sqrt(3)
    corners = (
        (0, -top),
        (half, -top / 2),
        (half, top / 2),
        (0, top),
        (-half, top / 2),
        (-half, -top / 2),
    )
    m = METRE
    return [(22.5 + (x + 2 * y) / (2 * m), 22.5 + (x - 2 * y) / (2 * m)) for x, y in corners]


def _air_within(points: Sequence[tuple[float, float]], k: float = 1.0) -> list[tuple[float, float]]:
    """The part of the flat outline `points` (u, v) on the ground of the works."""
    hexagon = _air_hexagon(k)
    out = [(u, v, 0.0) for u, v in points]
    for (u0, v0), (u1, v1) in zip(hexagon, [*hexagon[1:], hexagon[0]], strict=True):

        def keep(q: P3, u0: float = u0, v0: float = v0, u1: float = u1, v1: float = v1) -> float:
            return (v1 - v0) * (q[0] - u0) - (u1 - u0) * (q[1] - v0)

        out = _air_clipped(out, keep)
        if len(out) < 3:
            return []
    return [(q[0], q[1]) for q in out]


def _air_yard(inset: Sequence[float]) -> list[Point]:
    """The ground of the works inside the hexagon of its cell, in painter units: each of its six
    edges, from the upper right one on round the cell, moved `inset` units in, so the edges of the
    yard run along the roads round the cell."""
    half = AIR_PLATE_HALF
    top = half / math.sqrt(3)
    corners = [(0, -top), (half, -top / 2), (half, top / 2), (0, top), (-half, top / 2)]
    corners.append((-half, -top / 2))
    shape: list[P3] = [(-2 * half, -2 * half, 0), (2 * half, -2 * half, 0)]
    shape += [(2 * half, 2 * half, 0), (-2 * half, 2 * half, 0)]
    for (x0, y0), (x1, y1), d in zip(corners, [*corners[1:], corners[0]], inset, strict=True):
        long = math.dist((x0, y0), (x1, y1))
        nx, ny = (y0 - y1) / long, (x1 - x0) / long

        def keep(
            q: P3, x0: float = x0, y0: float = y0, nx: float = nx, ny: float = ny, d: float = d
        ) -> float:
            return (q[0] - x0) * nx + (q[1] - y0) * ny - d

        shape = _air_clipped(shape, keep)
    return [(q[0], q[1]) for q in shape]


def _air_apron(p: Painter, inset: Sequence[float], seed: int = 0) -> list[Point]:
    """The concrete apron of the works, kerbed, over the hexagon of its cell set `inset` in; its
    outline."""
    outline = _air_yard(inset)
    grounds.lay(p, outline, "concrete", kerb=True, seed=seed)
    return outline


def _air_inside(q: Point, shape: Sequence[Point]) -> bool:
    """Whether the point `q` of the sprite lies inside the convex outline `shape`."""
    sides = [
        (b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0])
        for a, b in zip(shape, [*shape[1:], shape[0]], strict=True)
    ]
    return all(s >= 0 for s in sides) or all(s <= 0 for s in sides)


def _air_segment_in(
    shape: Sequence[tuple[float, float]],
    a: tuple[float, float],
    b: tuple[float, float],
    trim: float = 0.0,
) -> tuple[tuple[float, float], tuple[float, float]] | None:
    """The part of the straight line from `a` to `b` inside the convex `shape`, `trim` metres
    short of its edges at both ends."""
    t0, t1 = 0.0, 1.0
    n = len(shape)
    area = sum(
        shape[i][0] * shape[(i + 1) % n][1] - shape[(i + 1) % n][0] * shape[i][1] for i in range(n)
    )
    sign = 1 if area > 0 else -1
    for i in range(n):
        (u0, v0), (u1, v1) = shape[i], shape[(i + 1) % n]
        sa, sb = (sign * ((u1 - u0) * (q[1] - v0) - (v1 - v0) * (q[0] - u0)) for q in (a, b))
        if sa < 0 and sb < 0:
            return None
        if sa < 0 or sb < 0:
            t = sa / (sa - sb)
            if sa < 0:
                t0 = max(t0, t)
            else:
                t1 = min(t1, t)
    cut = trim / max(1e-9, math.dist(a, b))
    t0, t1 = t0 + cut, t1 - cut
    if t1 <= t0:
        return None

    def at(t: float) -> tuple[float, float]:
        return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t

    return at(t0), at(t1)


def _air_arc_mark(
    p: Painter,
    centre: tuple[float, float],
    r: float,
    a0: float,
    a1: float,
    wide: float,
    colour: RGB,
    within: Sequence[Point] | None = None,
) -> None:
    """A curved mark on the ground, such as a tyre's skid or a painted turn, round `centre`,
    kept to the outline `within` if given."""
    steps = 10
    points = [
        AIR_SITE.at(
            centre[0] + r * math.cos(math.radians(a0 + (a1 - a0) * k / steps)),
            centre[1] + r * math.sin(math.radians(a0 + (a1 - a0) * k / steps)),
        )
        for k in range(steps + 1)
    ]
    for a, b in itertools.pairwise(points):
        if within is None or (_air_inside(a, within) and _air_inside(b, within)):
            _bar(p, a, b, wide * METRE, colour)


def _air_stain(p: Painter, u: float, v: float, r: float, colour: RGB = (96, 96, 98)) -> None:
    """A soft dark stain of spilt oil on the ground at (u, v), `r` metres across."""
    x, y = AIR_SITE.at(u, v)
    p.soft(
        [(x - r * METRE, y - r * METRE / 2, x + r * METRE, y + r * METRE / 2)], colour, 0.32, 0.4
    )


# Hangars ----------------------------------------------------------------------------------

AIR_CLADDING: RGB = (186, 192, 200)
AIR_GALVANISED: RGB = (168, 175, 186)
AIR_STEELWORK: RGB = (92, 100, 112)
AIR_ROOFLIGHT: RGB = (186, 208, 222)
AIR_GLASS_GREY: RGB = (96, 120, 142)
AIR_DOOR_BLUE: RGB = (118, 158, 196)
AIR_PLINTH_GREY: RGB = (150, 148, 142)
AIR_INTERIOR: RGB = (44, 48, 56)
AIR_FLOOR: RGB = (128, 128, 124)


@dataclass(frozen=True)
class Hangar:
    """A hangar standing on u0..u1 and v0..v1, its doors across the lit end at v0, its walls
    `wall` high under a curved roof rising `rise` more, the doorway `door` high under a header
    `beam` deep; clad in `skin`, its `leaves` sliding doors either side in `leaf`, a `band` of
    colour under its eaves if given, and `offices` storeys of them along its shaded side."""

    u0: float
    u1: float
    v0: float
    v1: float
    wall: float
    rise: float
    door: float
    beam: float = 1.3
    skin: RGB = AIR_CLADDING
    leaf: RGB = AIR_DOOR_BLUE
    leaves: int = 3
    band: RGB | None = None
    offices: int = 0
    sign: float = 3.2

    def roof(self, u: float) -> float:
        """How high the roof stands over `u`: a segment of a circle from eave to eave."""
        half = (self.u1 - self.u0) / 2
        r = (half**2 + self.rise**2) / (2 * self.rise)
        d = u - (self.u0 + half)
        return self.wall + math.sqrt(max(0.0, r**2 - d**2)) - (r - self.rise)

    def outline(self) -> list[P3]:
        """The corners of its body, for the shadow it throws."""
        points = []
        for v in (self.v0, self.v1):
            points += [(self.u0, v, 0.0), (self.u1, v, 0.0)]
            points += [(u, v, self.roof(u)) for u in _air_steps(self.u0, self.u1, 8)]
        return points


def _air_steps(a: float, b: float, n: int) -> list[float]:
    """`n` + 1 points evenly from `a` to `b`."""
    return [a + (b - a) * k / n for k in range(n + 1)]


def _air_hull(points: Sequence[tuple[float, float]]) -> list[tuple[float, float]]:
    """The convex outline round `points`."""
    pts = sorted(set(points))
    if len(pts) < 3:
        return list(pts)

    def cross(o: tuple[float, float], a: tuple[float, float], b: tuple[float, float]) -> float:
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower: list[tuple[float, float]] = []
    for q in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], q) <= 0:
            lower.pop()
        lower.append(q)
    upper: list[tuple[float, float]] = []
    for q in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], q) <= 0:
            upper.pop()
        upper.append(q)
    return lower[:-1] + upper[:-1]


def _air_thrown(points: Sequence[P3]) -> list[P3]:
    """The outline on the ground of the shadow a solid with corners `points` throws."""
    flat = [(u + z * AIR_THROW[0], v + z * AIR_THROW[1]) for u, v, z in points]
    return [(u, v, 0.0) for u, v in _air_hull(flat)]


def _air_box(
    p: Painter,
    u0: float,
    u1: float,
    v0: float,
    v1: float,
    z0: float,
    z1: float,
    colour: RGB,
    top: RGB | None = None,
) -> tuple[Face, Face]:
    """A block on u0..u1, v0..v1 from `z0` up to `z1`; its lit and shaded walls."""
    x, y = AIR_SITE.at((u0 + u1) / 2, (v0 + v1) / 2, z0)
    m = METRE
    p.hall(x, y, (u1 - u0) * m, (v1 - v0) * m, (z1 - z0) * m, colour, top)
    return Face(AIR_SITE, u0, v0, True), Face(AIR_SITE, u1, v0, False)


def _air_hangar(p: Painter, h: Hangar, within: Callable[[], None] | None = None) -> None:
    """A hangar of profiled steel under a curved roof of galvanised sheet with rooflights and a
    ventilator along its crown: its lit end a great doorway under a deep header and a fan of
    glazing, its sliding doors pushed aside in stacks, the inside showing through, and its long
    shaded side banded with windows between its stanchions."""
    width, depth = h.u1 - h.u0, h.v1 - h.v0
    front = Face(AIR_SITE, h.u0, h.v0, True)
    side = Face(AIR_SITE, h.u1, h.v0, False)
    a, b = 0.7, width - 0.7
    _pane(p, front, a, b, 0, h.door, AIR_INTERIOR)
    deep = min(1.6 * h.door, depth - 0.6)

    def floor(reach: float, colour: RGB) -> None:
        _air_flat(
            p,
            [
                (h.u0 + a, h.v0),
                (h.u0 + b, h.v0),
                (h.u0 + b, h.v0 + reach),
                (h.u0 + a, h.v0 + reach),
            ],
            colour,
        )

    floor(deep, shade(AIR_FLOOR, 0.55))
    floor(deep * 0.4, shade(AIR_FLOOR, 0.72))
    floor(deep * 0.12, AIR_FLOOR)
    inner = Face(AIR_SITE, h.u0 + 0.4, h.v0, False)
    _pane(p, inner, 0, depth, 0, h.wall, (96, 100, 108), k=0.7)
    _pane(p, inner, 0, depth, h.wall - 2.6, h.wall - 1.2, (150, 170, 186), k=0.8)
    if within is not None:
        within()
    _pane(p, side, 0, depth, 0, h.wall, h.skin)
    rib = 0.75 if h.offices == 0 else 0.6
    s = 0.4
    while s < depth:
        _rod(p, side, (s, 1.0), (s, h.wall), 0.09, shade(h.skin, 0.88))
        s += rib
    _pane(p, side, 0, depth, 0, 1.0, AIR_PLINTH_GREY)
    bays = max(3, round(depth / 4.5))
    for k in range(bays):
        s0, s1 = depth * k / bays + 0.5, depth * (k + 1) / bays - 0.5
        _pane(p, side, s0, s1, h.wall - 2.7, h.wall - 1.1, AIR_GLASS_GREY)
        for t in _air_steps(s0, s1, 4)[1:-1]:
            _rod(p, side, (t, h.wall - 2.7), (t, h.wall - 1.1), 0.1, (60, 66, 76))
        _rod(p, side, (s0, h.wall - 1.9), (s1, h.wall - 1.9), 0.08, (60, 66, 76))
        _ledge(p, side, s0 - 0.1, s1 + 0.1, h.wall - 2.7, 0.12, 0.12, (210, 210, 206))
    if h.band is not None:
        _pane(p, side, 0, depth, h.wall - 4.6, h.wall - 3.2, h.band)
    for storey in range(h.offices):
        z0 = 1.4 + 3.4 * storey
        _pane(p, side, 0.6, depth - 0.6, z0, z0 + 1.7, (66, 86, 110))
        for t in _air_steps(0.6, depth - 0.6, round((depth - 1.2) / 1.2)):
            _rod(p, side, (t, z0), (t, z0 + 1.7), 0.08, (226, 230, 236))
        _ledge(p, side, 0.5, depth - 0.5, z0, 0.15, 0.12, (214, 216, 218))
    for k in range(bays + 1):
        t = depth * k / bays
        _rod(p, side, (t, 0), (t, h.wall), 0.42, shade(h.skin, 0.94))
        _rod(p, side, (t + 0.12, 0.3), (t + 0.12, h.wall - 0.2), 0.12, shade(h.skin, 1.08))
    _pane(p, side, 1.6, 2.9, 0, 2.3, (60, 64, 72))
    _ledge(p, side, 1.4, 3.1, 2.6, 0.6, 0.15, AIR_STEELWORK)
    _ledge(p, side, 0, depth, h.wall, 0.3, 0.3, shade(AIR_GALVANISED, 0.9))
    _air_vault(p, h)
    _air_gable(p, h, front, a, b)
    stack = min(4.4, width / 5.5)
    for k in reversed(range(h.leaves)):
        o = 0.3 + 0.3 * (h.leaves - 1 - k)
        _air_door_leaf(
            p, front, (0.15 + 0.45 * k, 0.15 + 0.45 * k + stack), h.door + 0.25, o, h.leaf, True
        )
    for k in reversed(range(h.leaves)):
        o = 0.3 + 0.3 * (h.leaves - 1 - k)
        span = (width - 0.15 - 0.45 * k - stack, width - 0.15 - 0.45 * k)
        _air_door_leaf(p, front, span, h.door + 0.25, o, h.leaf, False)
    for o in (0.25, 1.0):
        x0, x1 = front.at(0.2, 0, o + 0.4), front.at(width - 0.2, 0, o + 0.4)
        _bar(p, x0, x1, 0.12 * METRE, (110, 108, 104))


def _air_vault(p: Painter, h: Hangar) -> None:
    """The curved roof: strips of galvanised sheet from eave to eave, ribbed across, with bands
    of rooflights on either side of the crown and a ventilator along it."""
    us = _air_steps(h.u0 - 0.35, h.u1 + 0.35, 22)
    v0, v1 = h.v0 - 0.45, h.v1 + 0.3
    inside = ((h.u0 + h.u1) / 2, (h.v0 + h.v1) / 2, h.wall - 3)
    strips = []
    for ua, ub in itertools.pairwise(us):
        strips.append(
            Facet(
                (
                    (ua, v0, h.roof(ua)),
                    (ub, v0, h.roof(ub)),
                    (ub, v1, h.roof(ub)),
                    (ua, v1, h.roof(ua)),
                ),
                AIR_GALVANISED,
                inside,
                0.35,
            )
        )
    _air_show(p, strips, ordered=False)
    width = h.u1 - h.u0
    for ua, ub in itertools.pairwise(us):
        n = _air_facing(
            Facet(
                ((ua, v0, h.roof(ua)), (ub, v0, h.roof(ub)), (ub, v1, h.roof(ub))),
                AIR_GALVANISED,
                inside,
            )
        )
        if n is None:
            continue
        rib = shade(_air_lit(AIR_GALVANISED, n, 0.35), 0.9)
        v = v0 + 0.5
        while v < v1:
            _bar(
                p, AIR_SITE.at(ua, v, h.roof(ua)), AIR_SITE.at(ub, v, h.roof(ub)), 0.1 * METRE, rib
            )
            v += 0.7
    bays = max(3, round((h.v1 - h.v0) / 4.5))
    for f0, f1 in ((0.2, 0.3), (0.7, 0.8)):
        ua, ub = h.u0 + width * f0, h.u0 + width * f1
        for k in range(bays):
            va = h.v0 + (h.v1 - h.v0) * k / bays + 0.7
            vb = h.v0 + (h.v1 - h.v0) * (k + 1) / bays - 0.7
            lift = 0.06
            corners = (
                (ua, va, h.roof(ua) + lift),
                (ub, va, h.roof(ub) + lift),
                (ub, vb, h.roof(ub) + lift),
                (ua, vb, h.roof(ua) + lift),
            )
            _air_show(p, [Facet(corners, AIR_ROOFLIGHT, inside, 0.8)])
            for t in (0.33, 0.66):
                um = ua + (ub - ua) * t
                _bar(
                    p,
                    AIR_SITE.at(um, va, h.roof(um) + lift),
                    AIR_SITE.at(um, vb, h.roof(um) + lift),
                    0.08 * METRE,
                    shade(AIR_ROOFLIGHT, 0.7),
                )
    uc = (h.u0 + h.u1) / 2
    top = h.roof(uc)
    va, vb = h.v0 + 2, h.v1 - 2
    _air_show(p, _air_block(uc - 0.45, uc + 0.45, va, vb, top - 0.1, top + 0.55, (150, 156, 166)))
    _air_show(
        p,
        _air_block(uc - 0.7, uc + 0.7, va - 0.2, vb + 0.2, top + 0.55, top + 0.7, (176, 182, 192)),
    )
    for v in _air_steps(va + 0.3, vb - 0.3, round((vb - va) / 0.6)):
        _bar(
            p,
            AIR_SITE.at(uc + 0.45, v, top + 0.05),
            AIR_SITE.at(uc + 0.45, v, top + 0.5),
            0.07 * METRE,
            (96, 100, 110),
        )


def _air_block(
    u0: float,
    u1: float,
    v0: float,
    v1: float,
    z0: float,
    z1: float,
    colour: RGB,
    gloss: float = 0.0,
) -> list[Facet]:
    """The faces of a block standing on u0..u1, v0..v1 from `z0` up to `z1`."""
    c = ((u0 + u1) / 2, (v0 + v1) / 2, (z0 + z1) / 2)
    return [
        Facet(((u0, v0, z1), (u1, v0, z1), (u1, v1, z1), (u0, v1, z1)), colour, c, gloss),
        Facet(((u0, v0, z0), (u1, v0, z0), (u1, v0, z1), (u0, v0, z1)), colour, c, gloss),
        Facet(((u1, v0, z0), (u1, v1, z0), (u1, v1, z1), (u1, v0, z1)), colour, c, gloss),
    ]


def _air_gable(p: Painter, h: Hangar, front: Face, a: float, b: float) -> None:
    """The lit end of a hangar round its doorway: piers either side, a lattice header over it
    (a deep box girder on a big one) bearing the works' sign, a fan of glazing under the curve
    of the roof and a deep verge along it."""
    width = h.u1 - h.u0
    us = _air_steps(0, width, 24)
    top = [front.at(s, h.roof(h.u0 + s)) for s in reversed(us)]
    p.polygon([front.at(0, h.door), front.at(width, h.door), *top], h.skin)
    _pane(p, front, 0, a, 0, h.door, h.skin)
    _pane(p, front, b, width, 0, h.door, h.skin)
    _pane(p, front, 0, a, 0, 1.0, AIR_PLINTH_GREY)
    _pane(p, front, b, width, 0, 1.0, AIR_PLINTH_GREY)
    beam = h.beam
    if beam < 2:
        _pane(p, front, 0, width, h.door, h.door + beam, AIR_STEELWORK)
        s = 0.0
        step = 1.2
        while s < width - 0.1:
            for z0, z1, d in ((0.12, beam - 0.12, step / 2), (beam - 0.12, 0.12, step / 2)):
                _rod(
                    p,
                    front,
                    (s, h.door + z0),
                    (s + d, h.door + z1),
                    0.12,
                    shade(AIR_STEELWORK, 1.45),
                )
                s += d
        for z in (0.1, beam - 0.08):
            _rod(p, front, (0, h.door + z), (width, h.door + z), 0.16, shade(AIR_STEELWORK, 1.6))
    else:
        _pane(p, front, 0, width, h.door, h.door + beam, shade(h.skin, 0.92))
        _pane(p, front, 0, width, h.door, h.door + 0.5, shade(AIR_STEELWORK, 1.2))
        for t in _air_steps(0, width, round(width / 3)):
            _rod(p, front, (t, h.door + 0.5), (t, h.door + beam), 0.12, shade(h.skin, 0.8))
        _ledge(p, front, 0, width, h.door + beam, 0.3, 0.3, shade(h.skin, 1.02))
    if h.band is not None:
        z0, z1 = h.door + beam + 0.2, h.door + beam + 1.6
        rim = [(t, min(z1, h.roof(h.u0 + t) - 0.3)) for t in _air_steps(0, width, 24)]
        rim = [(t, z) for t, z in rim if z > z0]
        if len(rim) >= 2:
            p.polygon(
                [
                    front.at(rim[0][0], z0),
                    front.at(rim[-1][0], z0),
                    *[front.at(t, z) for t, z in reversed(rim)],
                ],
                h.band,
            )
    g0 = h.door + beam + (2.2 if h.band is not None else 0.6)
    inset = 1.6
    rim = [(s, h.roof(h.u0 + s) - 1.0) for s in _air_steps(inset, width - inset, 20)]
    glazed = [(s, z) for s, z in rim if z > g0 + 0.3]
    if glazed:
        s0, s1 = glazed[0][0], glazed[-1][0]
        p.polygon(
            [front.at(s0, g0), front.at(s1, g0), *[front.at(s, z) for s, z in reversed(glazed)]],
            (160, 186, 204),
        )
        p.polygon(
            [front.at(s0, g0), front.at(s1, g0), front.at(s1, g0 + 0.8), front.at(s0, g0 + 0.8)],
            (182, 204, 220),
        )
        s = s0
        while s <= s1 + 1e-6:
            zt = h.roof(h.u0 + s) - 1.0
            _rod(p, front, (s, g0), (s, zt), 0.12, (88, 98, 112))
            s += 1.3
        z = g0 + 1.0
        while True:
            span = [s for s, zt in glazed if zt >= z]
            if len(span) < 2:
                break
            _rod(p, front, (span[0], z), (span[-1], z), 0.1, (88, 98, 112))
            z += 1.0
    edge = [h.roof(h.u0 + s) for s in us]
    ribbon = [front.at(s, z + 0.2, 0.45) for s, z in zip(us, edge, strict=True)]
    ribbon += [front.at(s, z - 0.45, 0.45) for s, z in reversed(list(zip(us, edge, strict=True)))]
    p.polygon(ribbon, shade(AIR_GALVANISED, 0.82))
    _air_sign(p, front, width / 2, h.door + beam * 0.12, h.door + beam * 0.88, h.sign)


def _air_sign(p: Painter, face: Face, s: float, z0: float, z1: float, half: float) -> None:
    """The works' sign on a wall: a deep blue board with a white pair of wings on it."""
    _pane(p, face, s - half, s + half, z0, z1, AIR_DEEP_BLUE, o=0.05)
    k, high = half / 3.2, z1 - z0
    wing = [
        (-2.4, 0.6),
        (-0.35, 0.32),
        (0, 0.1),
        (0.35, 0.32),
        (2.4, 0.6),
        (0.35, 0.5),
        (0, 0.85),
        (-0.35, 0.5),
    ]
    p.polygon([face.at(s + k * ds, z1 - high * dz, 0.07) for ds, dz in wing], (240, 242, 246))


def _air_door_leaf(
    p: Painter, face: Face, span: tuple[float, float], high: float, o: float, colour: RGB, end: bool
) -> None:
    """A sliding hangar door pushed aside, standing `o` out from the wall over `span` along it:
    panelled steel with a row of small windows near its top, its end showing if `end`."""
    s0, s1 = span
    _pane(p, face, s0, s1, 0, high, colour, o)
    _pane(p, face, s0, s1, 0, 0.6, shade(colour, 0.7), o)
    for z in _air_steps(0, high, max(2, round(high / 4)))[1:-1]:
        _rod(p, face, (s0, z), (s1, z), 0.1, shade(colour, 0.82), o)
    for t in _air_steps(s0, s1, 3)[1:-1]:
        _rod(p, face, (t, 0.6), (t, high - 0.2), 0.1, shade(colour, 0.82), o)
    for k in range(3):
        w0 = s0 + (s1 - s0) * (k + 0.2) / 3
        w1 = s0 + (s1 - s0) * (k + 0.8) / 3
        _pane(p, face, w0, w1, high - 1.6, high - 0.8, AIR_GLASS_GREY, o)
    _rod(p, face, (s0, high - 0.05), (s1, high - 0.05), 0.12, shade(colour, 1.2), o)
    if end:
        a = face.at
        p.polygon(
            [a(s1, 0, o), a(s1, 0, o - 0.22), a(s1, high, o - 0.22), a(s1, high, o)],
            shade(colour, 0.7),
        )


# Yard -------------------------------------------------------------------------------------

AIR_RENDER: RGB = (236, 234, 226)
AIR_FELT: RGB = (96, 98, 104)
AIR_WINDSOCK: RGB = (236, 104, 40)
AIR_BOWSER_RED: RGB = (176, 44, 40)


def _air_beside(pose: AirPose, x: float, y: float, turn: float) -> AirPose:
    """A pose on the ground `x` metres forward of `pose` and `y` to its left, turned `turn`
    degrees further round: where a vehicle serving an aircraft stands."""
    u, v, _ = pose.at(x, y, 0)
    return AirPose(u, v, pose.heading + turn, 0)


def _air_solid(
    pose: AirPose,
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z0: float,
    z1: float,
    colour: RGB,
    gloss: float = 0.0,
) -> list[Facet]:
    """The faces of a block x0..x1 long, y0..y1 wide and z0..z1 high in `pose`'s own way."""
    corners = [pose.at(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    inside = _air_middle(corners)
    faces = ((0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5))
    return [Facet(tuple(corners[i] for i in face), colour, inside, gloss) for face in faces]


def _air_windsock(p: Painter, u: float, v: float, heading: float) -> None:
    """A windsock on a slim mast: an orange and white cone filled by the wind, drooping a little."""
    m = METRE
    high = 6.5
    _bar(p, AIR_SITE.at(u, v, 0), AIR_SITE.at(u, v, high + 0.4), 0.16 * m, (226, 226, 222))
    _bar(
        p,
        AIR_SITE.at(u + 0.08, v, 0),
        AIR_SITE.at(u + 0.08, v, high + 0.4),
        0.06 * m,
        (150, 150, 150),
    )
    pose = AirPose(u, v, heading, high, -10)
    bands = 5
    long = 3.4
    for k in range(bands):
        f0, f1 = k / bands, (k + 1) / bands
        colour = AIR_WINDSOCK if k % 2 == 0 else AIR_LIVERY_WHITE
        r0, r1 = 0.5 - 0.24 * f0, 0.5 - 0.24 * f1
        _air_show(
            p, _air_tube(pose, long * f1, long * f0, 0, 0, ((0, r1), (1, r0)), colour, 0.1, 12)
        )
    _air_show(p, [_air_disc(pose, 0, 0, 0, 0.52, (60, 60, 60))])
    _air_show(p, _air_tube(pose, 0, 0.12, 0, 0, ((0, 0.52), (1, 0.52)), (80, 80, 84), 0.3, 12))


def _air_bowser(pose: AirPose) -> list[list[Facet]]:
    """A fuel bowser of the 1930s: a red tank lorry with a rounded bonnet, its hose reel at the
    back and its cab's windows dark."""
    parts: list[list[Facet]] = []
    wheels: list[Facet] = []
    for x in (-1.9, 1.6):
        for y in (-0.95, 0.95):
            wheels += _air_wheel(pose, x, y, 0.45)
    parts.append(wheels)
    parts.append(_air_solid(pose, -3.0, 2.9, -0.9, 0.9, 0.45, 0.85, (40, 40, 44)))
    parts.append(
        _air_tube(
            pose,
            -2.9,
            0.6,
            0,
            1.75,
            ((0, 0.86), (0.04, 0.95), (0.96, 0.95), (1, 0.86)),
            AIR_BOWSER_RED,
            0.5,
            14,
        )
    )
    parts.append(_air_solid(pose, 0.8, 2.0, -0.95, 0.95, 0.85, 2.55, AIR_BOWSER_RED, 0.3))
    parts.append(_air_solid(pose, 0.85, 1.95, -0.96, 0.96, 1.75, 2.35, (40, 52, 70), 0.6))
    parts.append(_air_solid(pose, 2.0, 3.0, -0.7, 0.7, 0.85, 1.75, AIR_BOWSER_RED, 0.3))
    parts.append(_air_solid(pose, 2.95, 3.05, -0.6, 0.6, 0.95, 1.6, (200, 200, 196), 0.6))
    parts.append(_air_solid(pose, -3.2, -2.9, -0.7, 0.7, 0.9, 1.9, (70, 70, 74)))
    return parts


def _air_watch_office(p: Painter, u0: float, u1: float, v0: float, v1: float) -> None:
    """The watch office of the 1930s: two storeys of white render with long bands of steel
    windows and a blue door, a flat roof railed round, and the glazed control room on it with a
    mast and a beacon."""
    high = 6.6
    lit, side = _air_box(p, u0, u1, v0, v1, 0, high, AIR_RENDER, AIR_FELT)
    width, depth = u1 - u0, v1 - v0
    for face, long in ((lit, width), (side, depth)):
        _pane(p, face, 0, long, 0, 0.6, (176, 172, 162))
        for z0 in (1.1, 4.2):
            _pane(p, face, 0.5, long - 0.5, z0, z0 + 1.5, (58, 74, 96))
            for t in _air_steps(0.5, long - 0.5, max(2, round((long - 1) / 0.9))):
                _rod(p, face, (t, z0), (t, z0 + 1.5), 0.08, (230, 232, 236))
            _rod(p, face, (0.5, z0 + 1.0), (long - 0.5, z0 + 1.0), 0.07, (230, 232, 236))
            _ledge(p, face, 0.4, long - 0.4, z0, 0.15, 0.12, (210, 208, 200))
        _ledge(p, face, 0, long, 3.4, 0.3, 0.2, AIR_RENDER)
        _pane(p, face, 0, long, high - 0.45, high, AIR_SKY_BLUE)
    _pane(p, lit, width - 2.2, width - 0.9, 0, 2.5, AIR_DEEP_BLUE)
    _ledge(p, lit, width - 2.5, width - 0.6, 2.8, 1.0, 0.15, AIR_RENDER)
    for face, long in ((lit, width), (side, depth)):
        _ledge(p, face, -0.05, long + 0.05, high + 0.1, 0.15, 0.25, (214, 212, 204))
    cu0, cu1, cv0, cv1 = u0 + 1.2, u1 - 1.0, v0 + 2.0, v1 - 1.6
    glass = (128, 168, 196)
    c_lit, c_side = _air_box(p, cu0, cu1, cv0, cv1, high, high + 2.7, glass, None)
    for face, long in ((c_lit, cu1 - cu0), (c_side, cv1 - cv0)):
        _pane(p, face, 0, long, 0, 0.8, AIR_RENDER)
        for t in _air_steps(0, long, max(2, round(long / 0.9))):
            _rod(p, face, (t, 0.8), (t, 2.7), 0.1, (238, 240, 244))
        _rod(p, face, (0, 2.3), (long, 2.3), 0.08, (238, 240, 244))
    _air_show(
        p,
        _air_block(
            cu0 - 0.5, cu1 + 0.5, cv0 - 0.5, cv1 + 0.5, high + 2.7, high + 3.0, (226, 226, 222)
        ),
    )
    mu, mv = (cu0 + cu1) / 2, (cv0 + cv1) / 2
    _bar(
        p,
        AIR_SITE.at(mu, mv, high + 3.0),
        AIR_SITE.at(mu, mv, high + 6.0),
        0.1 * METRE,
        (60, 62, 66),
    )
    x, y = AIR_SITE.at(mu, mv, high + 6.1)
    r = 0.22 * METRE
    p.blob(x - r, y - r, x + r, y + r, (236, 64, 50))
    for face, long, s0 in ((lit, width, 0.3), (side, depth, 0.3)):
        rail = Face(AIR_SITE, face.u, face.v, face.lit)
        for t in _air_steps(s0, long - 0.3, max(2, round(long / 1.2))):
            _rod(p, rail, (t, high + 0.35), (t, high + 1.3), 0.06, (60, 62, 66), 0.2)
        _rod(p, rail, (s0, high + 1.3), (long - 0.3, high + 1.3), 0.07, (60, 62, 66), 0.2)


def _air_prism(
    u: float,
    v: float,
    z0: float,
    z1: float,
    r0: float,
    r1: float,
    sides: int,
    colour: RGB,
    gloss: float = 0.0,
    cap: bool = True,
) -> list[Facet]:
    """An upright prism of `sides` faces round (u, v) from `z0` up to `z1`, `r0` across at its
    foot and `r1` at its head, closed on top if `cap`."""
    turn = math.pi / sides

    def ring(r: float, z: float) -> list[P3]:
        return [
            (
                u + r * math.cos(2 * math.pi * k / sides + turn),
                v + r * math.sin(2 * math.pi * k / sides + turn),
                z,
            )
            for k in range(sides)
        ]

    low, high = ring(r0, z0), ring(r1, z1)
    inside = (u, v, (z0 + z1) / 2)
    panels = [
        Facet((low[k], low[(k + 1) % sides], high[(k + 1) % sides], high[k]), colour, inside, gloss)
        for k in range(sides)
    ]
    if cap:
        panels.append(Facet(tuple(high), colour, (u, v, z0 - 1), gloss))
    return panels


def _air_tower(p: Painter, u: float, v: float, high: float) -> None:
    """A control tower of the jet age: a slim fluted concrete shaft with a service floor near its
    top, and a wide cab of tilted glass under a deep white roof, a mast and a beacon over it."""
    concrete = (214, 212, 206)
    _air_show(p, _air_prism(u, v, 0, high, 1.9, 1.6, 16, concrete, 0.1))
    for k in range(8):
        t = 2 * math.pi * k / 8 + 0.2
        cu, cv = u + 1.75 * math.cos(t), v + 1.75 * math.sin(t)
        if _air_dot((math.cos(t), math.sin(t), 0), _air_eye()) > 0.2:
            _bar(
                p,
                AIR_SITE.at(cu, cv, 0.5),
                AIR_SITE.at(cu, cv, high - 1),
                0.12 * METRE,
                shade(concrete, 0.86),
            )
    _air_show(p, _air_prism(u, v, high - 4.5, high - 1.5, 2.6, 2.6, 12, (236, 236, 232), 0.2))
    for z in (high - 3.8, high - 2.6):
        _air_show(p, _air_prism(u, v, z, z + 0.5, 2.62, 2.62, 12, (70, 90, 116), 0.6, cap=False))
    _air_show(p, _air_prism(u, v, high - 1.5, high - 0.8, 3.0, 3.2, 10, (236, 236, 232), 0.2))
    _air_show(
        p, _air_prism(u, v, high - 0.8, high + 2.4, 3.0, 3.6, 10, (92, 140, 176), 0.9, cap=False)
    )
    for k in range(10):
        t = 2 * math.pi * k / 10 + math.pi / 10
        a, b = (
            (u + 3.0 * math.cos(t), v + 3.0 * math.sin(t)),
            (u + 3.6 * math.cos(t), v + 3.6 * math.sin(t)),
        )
        if _air_dot((math.cos(t), math.sin(t), 0), _air_eye()) > 0:
            _bar(
                p,
                AIR_SITE.at(*a, high - 0.8),
                AIR_SITE.at(*b, high + 2.4),
                0.12 * METRE,
                (226, 230, 236),
            )
    _air_show(p, _air_prism(u, v, high + 2.4, high + 3.2, 4.0, 3.8, 10, (240, 240, 238), 0.2))
    _air_show(p, _air_prism(u, v, high + 3.2, high + 3.7, 2.0, 1.6, 10, (200, 202, 204)))
    _bar(
        p,
        AIR_SITE.at(u + 0.4, v, high + 3.6),
        AIR_SITE.at(u + 0.4, v, high + 8.0),
        0.12 * METRE,
        (70, 72, 76),
    )
    _bar(
        p,
        AIR_SITE.at(u - 0.8, v + 0.4, high + 3.6),
        AIR_SITE.at(u - 0.8, v + 0.4, high + 5.5),
        0.08 * METRE,
        (70, 72, 76),
    )
    x, y = AIR_SITE.at(u + 0.4, v, high + 8.1)
    r = 0.25 * METRE
    p.blob(x - r, y - r, x + r, y + r, (236, 64, 50))


def _air_fuel_tank(p: Painter, u: float, v: float, r: float, high: float) -> None:
    """A white tank of aviation fuel banded in blue, with a stair winding up it and a rail round
    its roof."""
    white = (234, 236, 238)
    _air_show(p, _air_prism(u, v, 0, high, r, r, 24, white, 0.25, cap=False))
    _air_show(
        p,
        _air_prism(
            u, v, high * 0.62, high * 0.74, r * 1.005, r * 1.005, 24, AIR_SKY_BLUE, 0.3, cap=False
        ),
    )
    roof = _air_prism(u, v, high, high + r * 0.18, r, r * 0.25, 24, shade(white, 0.96), 0.3)
    _air_show(p, roof)
    steps = 16
    for k in range(steps):
        t0 = math.radians(215 + 125 * k / steps)
        t1 = math.radians(215 + 125 * (k + 1) / steps)
        a = (u + r * 1.03 * math.cos(t0), v + r * 1.03 * math.sin(t0), high * k / steps)
        b = (u + r * 1.03 * math.cos(t1), v + r * 1.03 * math.sin(t1), high * (k + 1) / steps)
        c = (u + r * 1.16 * math.cos(t1), v + r * 1.16 * math.sin(t1), high * (k + 1) / steps)
        d = (u + r * 1.16 * math.cos(t0), v + r * 1.16 * math.sin(t0), high * k / steps)
        if _air_dot((math.cos(t0), math.sin(t0), 0), _air_eye()) > 0:
            p.polygon(
                [AIR_SITE.at(*a), AIR_SITE.at(*b), AIR_SITE.at(*c), AIR_SITE.at(*d)],
                (120, 124, 130),
            )
            _bar(
                p,
                AIR_SITE.at(d[0], d[1], d[2] + 1.0),
                AIR_SITE.at(c[0], c[1], c[2] + 1.0),
                0.07 * METRE,
                (80, 84, 90),
            )
            _bar(
                p, AIR_SITE.at(*d), AIR_SITE.at(d[0], d[1], d[2] + 1.0), 0.05 * METRE, (80, 84, 90)
            )


def _air_tug(pose: AirPose, colour: RGB = (236, 196, 50)) -> list[list[Facet]]:
    """A low aircraft tug: a heavy yellow body on four big tyres with a black bumper all round,
    a small cab at its back with an amber lamp on top, and a tow bar out front."""
    wheels: list[Facet] = []
    for x in (-1.3, 1.3):
        for y in (-1.2, 1.2):
            wheels += _air_wheel(pose, x, y, 0.55)
    bumper = _air_solid(pose, -2.3, 2.5, -1.15, 1.15, 0.3, 0.6, (40, 40, 44))
    body = _air_solid(pose, -2.2, 2.4, -1.1, 1.1, 0.6, 1.2, colour, 0.3)
    bonnet = _air_solid(pose, 0.2, 2.2, -0.9, 0.9, 1.2, 1.45, shade(colour, 0.95), 0.3)
    cab = _air_solid(pose, -2.1, -0.7, -1.0, 1.0, 1.2, 2.35, (50, 64, 84), 0.7)
    roof = _air_solid(pose, -2.2, -0.6, -1.1, 1.1, 2.35, 2.5, colour, 0.3)
    lamp = _air_solid(pose, -1.6, -1.2, -0.2, 0.2, 2.5, 2.75, (250, 160, 40), 0.5)
    bar = _air_solid(pose, 2.5, 5.2, -0.12, 0.12, 0.45, 0.6, (60, 62, 66))
    return [wheels, bar, bumper, body, bonnet, cab, roof, lamp]


def _air_stairs(pose: AirPose, high: float) -> list[list[Facet]]:
    """A passenger stair truck: a white chassis carrying a flight of steps rising to a landing
    at `high`, railed both sides."""
    wheels: list[Facet] = []
    for x in (-2.0, 2.0):
        for y in (-0.9, 0.9):
            wheels += _air_wheel(pose, x, y, 0.42)
    chassis = _air_solid(pose, -3.0, 3.0, -1.0, 1.0, 0.35, 1.0, (232, 234, 236), 0.3)
    cab = _air_solid(pose, -3.0, -1.6, -1.0, 1.0, 1.0, 2.2, (50, 64, 84), 0.5)
    flight: list[Facet] = []
    n = 8
    for k in range(n):
        x0 = -1.4 + 4.0 * k / n
        x1 = -1.4 + 4.0 * (k + 1) / n
        z = 1.0 + (high - 1.0) * (k + 1) / n
        flight += _air_solid(pose, x0, x1, -0.6, 0.6, 1.0, z, (200, 204, 210), 0.2)
    landing = _air_solid(pose, 2.6, 3.6, -0.7, 0.7, high - 0.2, high, (200, 204, 210), 0.2)
    rails = [
        _air_strut(pose, (-1.4, side * 0.65, 2.0), (3.6, side * 0.65, high + 1.0), 0.05)
        for side in (-1, 1)
    ]
    return [wheels, chassis, cab, flight, landing, rails]


def _air_tanker(pose: AirPose) -> list[list[Facet]]:
    """A modern fuel tanker: a white tank banded in blue on a three-axle chassis behind a cab."""
    wheels: list[Facet] = []
    for x in (-3.0, -1.8, 2.6):
        for y in (-1.05, 1.05):
            wheels += _air_wheel(pose, x, y, 0.5)
    chassis = _air_solid(pose, -4.2, 3.6, -1.0, 1.0, 0.5, 0.95, (50, 52, 56))
    tank = _air_tube(
        pose,
        -4.2,
        1.4,
        0,
        1.95,
        ((0, 0.95), (0.03, 1.05), (0.97, 1.05), (1, 0.95)),
        (236, 238, 240),
        0.6,
        16,
    )
    band = _air_tube(pose, -2.0, -1.2, 0, 1.95, ((0, 1.07), (1, 1.07)), AIR_SKY_BLUE, 0.5, 16)
    cab = _air_solid(pose, 1.8, 3.9, -1.15, 1.15, 0.95, 3.0, (236, 238, 240), 0.3)
    glass = _air_solid(pose, 3.4, 3.92, -1.0, 1.0, 2.0, 2.8, (50, 64, 84), 0.8)
    return [wheels, chassis, tank, band, cab, glass]


AIR_CRATE: RGB = (184, 142, 90)


def _air_crates(p: Painter, u: float, v: float, rows: Sequence[int], side: float = 1.4) -> None:
    """Wooden crates of parts `side` metres a side stacked at (u, v): a row of `rows[0]` along u,
    `rows[1]` on top of those and so on, each banded with darker battens."""
    for level, count in enumerate(rows):
        for k in range(count):
            u0 = u + (k + level * 0.5) * side
            z0 = level * side
            box = _air_block(
                u0, u0 + side * 0.96, v, v + side * 0.96, z0, z0 + side * 0.96, AIR_CRATE
            )
            _air_show(p, box)
            for face in (Face(AIR_SITE, u0, v, True), Face(AIR_SITE, u0 + side * 0.96, v, False)):
                _rod(
                    p,
                    face,
                    (0, z0 + side * 0.48),
                    (side * 0.96, z0 + side * 0.48),
                    0.1,
                    shade(AIR_CRATE, 0.72),
                )
                _rod(
                    p,
                    face,
                    (side * 0.48, z0),
                    (side * 0.48, z0 + side * 0.96),
                    0.1,
                    shade(AIR_CRATE, 0.72),
                )


def _air_drums(p: Painter, spots: Sequence[tuple[float, float]], colour: RGB) -> None:
    """Oil drums standing at `spots` (u, v), ringed near top and foot."""
    for u, v in sorted(spots, key=lambda q: q[0] - q[1]):
        _air_show(p, _air_prism(u, v, 0, 0.9, 0.3, 0.3, 10, colour, 0.3))
        for z in (0.2, 0.7):
            _air_show(
                p, _air_prism(u, v, z, z + 0.05, 0.31, 0.31, 10, shade(colour, 0.7), 0.2, cap=False)
            )


def _air_trestle(
    p: Painter, pose: AirPose, x: float, wide: float, high: float, colour: RGB = (120, 92, 64)
) -> None:
    """A timber trestle under a fuselage being built: splayed legs and a cross beam."""
    feet = [pose.at(x, side * wide / 2, 0) for side in (-1, 1)]
    feet = [(q[0], q[1], 0.0) for q in feet]
    top = [pose.at(x, side * wide * 0.3, 0) for side in (-1, 1)]
    for q, t in zip(feet, top, strict=True):
        _bar(p, AIR_SITE.at(*q), AIR_SITE.at(t[0], t[1], high), 0.22 * METRE, colour)
    _bar(
        p,
        AIR_SITE.at(top[0][0], top[0][1], high),
        AIR_SITE.at(top[1][0], top[1][1], high),
        0.3 * METRE,
        shade(colour, 0.85),
    )


# Works ------------------------------------------------------------------------------------


def _air_shadows(
    p: Painter,
    outline: Sequence[Point],
    solids: Sequence[Sequence[P3]],
    things: Sequence[Sequence[Facet]],
) -> None:
    """The shadows thrown over the ground of the works, kept to its `outline`: by the solids
    with corners `solids`, and by every facet of `things`, such as aircraft and vehicles."""
    shapes: list[Sequence[P3]] = [_air_thrown(s) for s in solids]
    for group in things:
        shapes += [panel.points for panel in group]
    _air_cast(p, outline, shapes, 0.32)


def _air_parts(a: Airframe, pose: AirPose, livery: Livery) -> list[Facet]:
    """Every facet of an aircraft, for the shadow it throws."""
    return [panel for group in _air_airframe_parts(a, pose, livery) for panel in group]


def plane_factory() -> Sprite:
    """An aircraft works of the propeller age filling its cell: two great hangars of corrugated
    steel under curved roofs, their sliding doors pushed aside on a new airliner, another
    standing on the concrete apron by its red fuel bowser, a biplane on the grass field, the
    white watch office with its glazed control room and an orange windsock."""
    p = Painter(72, 76, (36, 52))
    outline = [AIR_SITE.at(u, v) for u, v in _air_hexagon(AIR_FOOT_K)]
    apron = _air_apron(p, (1.5, 2.4, 1.5, 3.0, 10.5, 1.5))
    for (cu, cv), r, a0, a1 in (
        ((20, 8), 9, 160, 250),
        ((30, 12), 6, 200, 290),
        ((10, 14), 7, 280, 350),
    ):
        _air_arc_mark(p, (cu, cv), r, a0, a1, 0.3, AIR_TYRE_MARK, apron)
        _air_arc_mark(p, (cu + 0.4, cv + 0.5), r, a0 + 6, a1 - 12, 0.22, AIR_TYRE_MARK, apron)
    _bar(p, AIR_SITE.at(13, 21.5), AIR_SITE.at(13, 5.2), 0.3 * METRE, AIR_LINE_YELLOW)
    _bar(p, AIR_SITE.at(36.5, 25.0), AIR_SITE.at(36.5, 5.2), 0.3 * METRE, AIR_LINE_YELLOW)
    for u, v, r in ((15, 17, 1.6), (33, 9, 1.4), (40, 14, 1.0), (6, 10, 1.2)):
        _air_stain(p, u, v, r)
    h1 = Hangar(0, 26, 22, 48, 8, 5.5, 7)
    h2 = Hangar(28.5, 44.5, 25.5, 40.5, 6.5, 4, 5.5, leaves=2)
    inside = (AIRLINER_1930, AirPose(13, 27.5, -90, 1.7, 9), Livery())
    out = (AIRLINER_1930, AirPose(33, 13, -78, 1.7, 9), Livery())
    biplane = (
        BIPLANE,
        AirPose(14, -3, -30, 1.0, 11),
        Livery(
            crown=AIR_SKY_BLUE,
            cheat=AIR_DEEP_BLUE,
            belly=AIR_SKY_BLUE,
            fin=AIR_DEEP_BLUE,
            gloss=0.3,
        ),
    )
    bowser = _air_bowser(_air_beside(out[1], 5.5, -8.5, 100))
    office = (46, 52, 23, 31)
    _air_shadows(
        p,
        outline,
        [
            h1.outline(),
            h2.outline(),
            [(u, v, z) for u in office[:2] for v in office[2:] for z in (0, 9.5)],
        ],
        [_air_parts(*out), _air_parts(*inside), _air_parts(*biplane), *bowser],
    )
    _air_hangar(p, h1, lambda: _air_aircraft(p, *inside, keep=lambda q: q[1] - h1.v0))
    _air_aircraft(p, *inside, keep=lambda q: h1.v0 - q[1])
    built = AirPose(36.5, 34.5, -90, 1.7)

    def on_trestles() -> None:
        for x in (-4.5, 2.5):
            _air_trestle(p, built, x, 2.4, 0.9)
        bare = Livery(
            crown=AIR_ALUMINIUM,
            cheat=AIR_ALUMINIUM,
            belly=AIR_ALUMINIUM,
            fin=AIR_ALUMINIUM,
            gloss=0.8,
        )
        for group in _air_section(AIRLINER_1930, built, -8.25, 8.25, bare):
            _air_show(p, group)

    _air_hangar(p, h2, on_trestles)
    _air_windsock(p, -6, 14, 20)
    _air_watch_office(p, *office)
    _air_crates(p, 44.5, 16.5, (3, 2))
    _air_drums(p, [(47.2, 13.0), (48.0, 13.6), (47.3, 14.3), (48.1, 12.4)], AIR_DEEP_BLUE)
    _air_aircraft(p, *out)
    for group in bowser:
        _air_show(p, group)
    _air_aircraft(p, *biplane)
    return p.sprite()


TURBOPROP_LIVERY = Livery(
    crown=AIR_LIVERY_WHITE,
    cheat=AIR_DEEP_BLUE,
    belly=AIR_ALUMINIUM,
    fin=AIR_SKY_BLUE,
    wing=AIR_ALUMINIUM,
    engine=AIR_ALUMINIUM,
    gloss=0.7,
)
AIR_PRIMER: RGB = (156, 176, 120)
AIR_WORKS_WALL: RGB = (216, 218, 218)


def _air_section(
    a: Airframe, pose: AirPose, x0: float, x1: float, livery: Livery
) -> list[list[Facet]]:
    """The part of a fuselage from `x0` back to `x1` forward of its middle, as it stands on the
    line before it is joined to the rest: its open ends showing dark inside."""
    h = math.radians(pose.heading)
    du, dv = math.cos(h), math.sin(h)

    def along(q: P3) -> float:
        return (q[0] - pose.u) * du + (q[1] - pose.v) * dv

    skin = _air_cut(
        _air_cut(_air_fuselage(a, pose, livery), lambda q: along(q) - x0), lambda q: x1 - along(q)
    )
    ends = []
    for x, way in ((x0, -1), (x1, 1)):
        s = x / a.length + 0.5
        if 0.02 < s < 0.98:
            r, zc = _air_radius(a, s)
            disc = _air_disc(pose, x, 0, zc, r * 0.98, (58, 62, 70), AIR_SIDES)
            ends.append(replace(disc, inside=pose.at(x - way, 0, zc)))
    return [skin, ends]


def _air_cradle(p: Painter, pose: AirPose, x: float, wide: float, high: float) -> None:
    """A yellow cradle holding a fuselage on the line: two legs and a cross beam."""
    feet = [pose.at(x, side * wide / 2, 0) for side in (-1, 1)]
    feet = [(q[0], q[1], 0.0) for q in feet]
    for q in feet:
        _bar(p, AIR_SITE.at(*q), AIR_SITE.at(q[0], q[1], high), 0.3 * METRE, AIR_HAZARD_YELLOW)
    _bar(
        p,
        AIR_SITE.at(feet[0][0], feet[0][1], high),
        AIR_SITE.at(feet[1][0], feet[1][1], high),
        0.35 * METRE,
        shade(AIR_HAZARD_YELLOW, 0.85),
    )


def _air_assembly_hall(
    p: Painter,
    u0: float,
    u1: float,
    v0: float,
    v1: float,
    high: float,
    teeth: int,
    door: tuple[float, float, float],
    within: Callable[[], None],
) -> None:
    """The assembly hall of the 1950s: walls of pale render on a dark plinth with long bands of
    steel windows, a north-light roof of glazed teeth, and a great doorway in its long shaded
    side, its doors pushed aside on the fuselages on the line inside."""
    width, depth = u1 - u0, v1 - v0
    lit = Face(AIR_SITE, u0, v0, True)
    side = Face(AIR_SITE, u1, v0, False)
    d0, d1, dz = door
    _pane(p, side, d0, d1, 0, dz, AIR_INTERIOR)
    _air_flat(
        p,
        [(u1 - 0.3, v0 + d0), (u1 - 0.3, v0 + d1), (u1 - 2 * dz, v0 + d1), (u1 - 2 * dz, v0 + d0)],
        shade(AIR_FLOOR, 0.6),
    )
    _air_flat(
        p,
        [(u1 - 0.3, v0 + d0), (u1 - 0.3, v0 + d1), (u1 - 3, v0 + d1), (u1 - 3, v0 + d0)],
        shade(AIR_FLOOR, 0.8),
    )
    within()
    for face, long in ((lit, width), (side, depth)):
        if face is side:
            _pane(p, face, 0, d0, 0, high, AIR_WORKS_WALL)
            _pane(p, face, d1, long, 0, high, AIR_WORKS_WALL)
            _pane(p, face, d0, d1, dz, high, AIR_WORKS_WALL)
        else:
            _pane(p, face, 0, long, 0, high, AIR_WORKS_WALL)
        for a, b in ((0, d0), (d1, long)) if face is side else ((0, long),):
            _pane(p, face, a, b, 0, 1.2, (120, 116, 112))
            if b - a > 2:
                for z0 in (2.0, 5.2):
                    _pane(p, face, a + 0.8, b - 0.8, z0, z0 + 2.0, (70, 92, 118))
                    for t in _air_steps(a + 0.8, b - 0.8, max(2, round((b - a - 1.6) / 0.8))):
                        _rod(p, face, (t, z0), (t, z0 + 2.0), 0.08, (40, 50, 64))
                    _rod(p, face, (a + 0.8, z0 + 1.2), (b - 0.8, z0 + 1.2), 0.07, (40, 50, 64))
                    _ledge(p, face, a + 0.7, b - 0.7, z0, 0.18, 0.15, (200, 200, 196))
        _pane(p, face, 0, long, high - 0.8, high, AIR_SKY_BLUE)
    _pane(p, side, d0 - 0.3, d1 + 0.3, dz, dz + 0.9, AIR_STEELWORK)
    _air_sign(p, side, (d0 + d1) / 2, dz + 1.1, dz + 2.5, 3.0)
    _air_north_light_roof(p, u0, u1, v0, v1, high, teeth)
    stack = 3.2
    for k in reversed(range(3)):
        o = 0.3 + 0.3 * (2 - k)
        _air_door_leaf(
            p,
            side,
            (d0 - 0.15 - 0.45 * k - stack, d0 - 0.15 - 0.45 * k),
            dz + 0.2,
            o,
            AIR_DOOR_BLUE,
            False,
        )
        _air_door_leaf(
            p,
            side,
            (d1 + 0.15 + 0.45 * k, d1 + 0.15 + 0.45 * k + stack),
            dz + 0.2,
            o,
            AIR_DOOR_BLUE,
            True,
        )


def _air_north_light_roof(
    p: Painter, u0: float, u1: float, v0: float, v1: float, high: float, teeth: int
) -> None:
    """A roof of `teeth` glazed teeth across the hall: each a slope of grey sheet rising towards
    the shaded side to a wall of glazing facing it, framed in dark bars and capped along its
    crest."""
    rise = min(3.0, (u1 - u0) / teeth * 0.62)
    inside = ((u0 + u1) / 2, (v0 + v1) / 2, high - 2)
    sheet = (150, 156, 166)
    for k in range(teeth):
        a = u0 + (u1 - u0) * k / teeth
        b = u0 + (u1 - u0) * (k + 1) / teeth
        slope = Facet(
            (
                (a, v0 - 0.2, high),
                (b, v0 - 0.2, high + rise),
                (b, v1 + 0.2, high + rise),
                (a, v1 + 0.2, high),
            ),
            sheet,
            inside,
            0.3,
        )
        glass = Facet(
            ((b, v0, high), (b, v1, high), (b, v1, high + rise), (b, v0, high + rise)),
            (170, 198, 216),
            inside,
            0.6,
        )
        end = Facet(((a, v0, high), (b, v0, high), (b, v0, high + rise)), AIR_WORKS_WALL, inside)
        _air_show(p, [slope], ordered=False)
        n = _air_facing(slope)
        if n is not None:
            tone = shade(_air_lit(sheet, n, 0.3), 0.86)
            v = v0 + 0.6
            while v < v1:
                _bar(p, AIR_SITE.at(a, v, high), AIR_SITE.at(b, v, high + rise), 0.08 * METRE, tone)
                v += 0.9
        _air_show(p, [glass, end], ordered=False)
        for t in _air_steps(v0, v1, round((v1 - v0) / 1.3))[1:-1]:
            _bar(
                p,
                AIR_SITE.at(b, t, high),
                AIR_SITE.at(b, t, high + rise),
                0.1 * METRE,
                (70, 84, 100),
            )
        _bar(
            p,
            AIR_SITE.at(b, v0, high + rise * 0.5),
            AIR_SITE.at(b, v1, high + rise * 0.5),
            0.08 * METRE,
            (70, 84, 100),
        )
        _bar(
            p,
            AIR_SITE.at(b, v0 - 0.2, high + rise),
            AIR_SITE.at(b, v1 + 0.2, high + rise),
            0.2 * METRE,
            (206, 210, 216),
        )


def _air_tower_1950(p: Painter, u0: float, u1: float, v0: float, v1: float) -> None:
    """A control tower of the 1950s: three storeys of white render banded with blue windows, a
    railed balcony round the top and a cab of slanted glass under a flat roof, a radio mast and
    a beacon over it."""
    high = 10.0
    lit, side = _air_box(p, u0, u1, v0, v1, 0, high, AIR_RENDER, AIR_FELT)
    for face, long in ((lit, u1 - u0), (side, v1 - v0)):
        _pane(p, face, 0, long, 0, 0.7, (170, 166, 158))
        for z0 in (1.2, 4.4, 7.6):
            _pane(p, face, 0.6, long - 0.6, z0, z0 + 1.5, (62, 82, 108))
            for t in _air_steps(0.6, long - 0.6, max(2, round((long - 1.2) / 1.0))):
                _rod(p, face, (t, z0), (t, z0 + 1.5), 0.08, (232, 234, 238))
        _pane(p, face, 0, long, high - 0.5, high, AIR_SKY_BLUE)
    _pane(p, lit, 1.0, 2.4, 0, 2.6, AIR_DEEP_BLUE)
    _air_show(
        p, _air_block(u0 - 0.8, u1 + 0.8, v0 - 0.8, v1 + 0.8, high, high + 0.3, (226, 226, 222))
    )
    cu0, cu1, cv0, cv1 = u0 + 0.5, u1 - 0.5, v0 + 0.5, v1 - 0.5
    glass = (104, 150, 184)
    m = 0.5
    corners = [(cu0, cv0), (cu1, cv0), (cu1, cv1), (cu0, cv1)]
    out = [(cu0 - m, cv0 - m), (cu1 + m, cv0 - m), (cu1 + m, cv1 + m), (cu0 - m, cv1 + m)]
    inside = ((cu0 + cu1) / 2, (cv0 + cv1) / 2, high + 1.5)
    faces = []
    for k in range(4):
        a0, a1 = corners[k], corners[(k + 1) % 4]
        b0, b1 = out[k], out[(k + 1) % 4]
        faces.append(
            Facet(
                ((*a0, high + 0.3), (*a1, high + 0.3), (*b1, high + 3.2), (*b0, high + 3.2)),
                glass,
                inside,
                0.9,
            )
        )
    _air_show(p, faces)
    for k in range(4):
        a0, a1 = corners[k], corners[(k + 1) % 4]
        b0, b1 = out[k], out[(k + 1) % 4]
        n = _air_facing(faces[k])
        if n is None:
            continue
        for t in _air_steps(0, 1, 4):
            lo = (a0[0] + (a1[0] - a0[0]) * t, a0[1] + (a1[1] - a0[1]) * t, high + 0.3)
            hi = (b0[0] + (b1[0] - b0[0]) * t, b0[1] + (b1[1] - b0[1]) * t, high + 3.2)
            _bar(p, AIR_SITE.at(*lo), AIR_SITE.at(*hi), 0.12 * METRE, (236, 238, 240))
    _air_show(
        p,
        _air_block(
            cu0 - 0.9, cu1 + 0.9, cv0 - 0.9, cv1 + 0.9, high + 3.2, high + 3.6, (236, 236, 232)
        ),
    )
    for face, long in ((lit, u1 - u0), (side, v1 - v0)):
        rail = Face(AIR_SITE, face.u, face.v, face.lit)
        for t in _air_steps(-0.6, long + 0.6, max(3, round(long / 1.0))):
            _rod(p, rail, (t, high + 0.3), (t, high + 1.3), 0.06, (60, 62, 66), 0.7)
        _rod(p, rail, (-0.6, high + 1.3), (long + 0.6, high + 1.3), 0.07, (60, 62, 66), 0.7)
    mu, mv = (u0 + u1) / 2, (v0 + v1) / 2
    _bar(
        p,
        AIR_SITE.at(mu, mv, high + 3.6),
        AIR_SITE.at(mu, mv, high + 7.5),
        0.1 * METRE,
        (60, 62, 66),
    )
    for z in (high + 5.0, high + 6.4):
        _bar(
            p,
            AIR_SITE.at(mu - 0.8, mv, z),
            AIR_SITE.at(mu + 0.8, mv, z),
            0.07 * METRE,
            (60, 62, 66),
        )
    x, y = AIR_SITE.at(mu, mv, high + 7.6)
    r = 0.22 * METRE
    p.blob(x - r, y - r, x + r, y + r, (236, 64, 50))


def _air_taxiway(p: Painter, edge: tuple[tuple[float, float], tuple[float, float]]) -> None:
    """A taxiway along the works' front edge: kerbed asphalt with the grass of the map either
    side, a yellow line down its middle and blue lamps along its sides."""
    near, far = 3.6, 9.0
    _air_strip(p, edge, near, far)
    (u0, v0), (u1, v1) = edge
    long = math.dist(edge[0], edge[1])
    du, dv = (u1 - u0) / long, (v1 - v0) / long
    nu, nv = -dv, du
    if (22.5 - u0) * nu + (22.5 - v0) * nv < 0:
        nu, nv = -nu, -nv
    hexagon = _air_within([(-40, -40), (90, -40), (90, 90), (-40, 90)], AIR_YARD_K - 0.01)
    mid = (near + far) / 2
    seg = _air_segment_in(
        hexagon,
        (u0 - du * 5 + nu * mid, v0 - dv * 5 + nv * mid),
        (u1 + du * 5 + nu * mid, v1 + dv * 5 + nv * mid),
        0.3,
    )
    if seg:
        _bar(p, AIR_SITE.at(*seg[0]), AIR_SITE.at(*seg[1]), 0.3 * METRE, AIR_LINE_YELLOW)
    t = 2.0
    while t < long - 1:
        for off in (near + 0.3, far - 0.3):
            x, y = AIR_SITE.at(u0 + du * t + nu * off, v0 + dv * t + nv * off, 0.3)
            r = 0.2 * METRE
            p.blob(x - r, y - r, x + r, y + r, (70, 120, 220))
        t += 6.0


def big_plane_factory() -> Sprite:
    """A bigger aircraft works of the 1950s filling its cell: a wide hangar under a curved roof
    with its doors pushed aside on a four-engined turboprop airliner, a long assembly hall under
    a north-light roof with the fuselages on its line showing through its great side doors,
    another airliner on the apron by its fuel bowser and tug, a control tower with a slanted
    glass cab, and a taxiway along the front."""
    p = Painter(72, 82, (36, 58))
    hexagon = _air_hexagon()
    outline = [AIR_SITE.at(u, v) for u, v in _air_hexagon(AIR_FOOT_K)]
    apron = _air_apron(p, (1.5, 2.4, 1.5, 6.6, 2.4, 1.5), seed=1)
    _air_taxiway(p, (hexagon[3], hexagon[4]))
    hangar = Hangar(-1, 31, 24, 48, 10, 6, 8.5, beam=2.4, leaves=4, band=AIR_SKY_BLUE, sign=6.0)
    for u0, v0, u1, v1 in ((15, 24, 15, 2), (40.5, 12.1, 40.5, 4)):
        _bar(p, AIR_SITE.at(u0, v0), AIR_SITE.at(u1, v1), 0.3 * METRE, AIR_LINE_YELLOW)
    for (cu, cv), r, a0, a1 in (
        ((24, 12), 8, 150, 230),
        ((8, 16), 6, 250, 330),
        ((30, 4), 6, 180, 250),
    ):
        _air_arc_mark(p, (cu, cv), r, a0, a1, 0.3, AIR_TYRE_MARK, apron)
        _air_arc_mark(p, (cu + 0.5, cv + 0.6), r, a0 + 5, a1 - 10, 0.25, AIR_TYRE_MARK, apron)
    for u, v, r in ((18, 14, 1.6), (30, 10, 1.3), (6, 9, 1.1)):
        _air_stain(p, u, v, r)
    inside = (TURBOPROP, AirPose(15, 29.5, -90, 2.3), TURBOPROP_LIVERY)
    out = (TURBOPROP, AirPose(17, 7, -58, 2.3), TURBOPROP_LIVERY)
    bowser = _air_bowser(AirPose(30.5, 13, -150, 0))
    tug = _air_tug(AirPose(5, 2, -20, 0), (236, 196, 50))
    hall = (34.5, 47.5, 12.1, 38.1, 8.0)
    tower = (-5.2, 0.6, 11, 17)
    line = AirPose(44.9, 25.1, 90, 1.9)
    _air_shadows(
        p,
        outline,
        [
            hangar.outline(),
            [(u, v, z) for u in hall[:2] for v in hall[2:4] for z in (0, 10.5)],
            [(u, v, z) for u in tower[:2] for v in tower[2:] for z in (0, 17)],
        ],
        [_air_parts(*out), _air_parts(*inside), *bowser, *tug],
    )
    _air_tower_1950(p, *tower)
    _air_hangar(p, hangar, lambda: _air_aircraft(p, *inside, keep=lambda q: q[1] - hangar.v0))
    _air_aircraft(p, *inside, keep=lambda q: hangar.v0 - q[1])

    def on_line() -> None:
        bare = Livery(
            crown=AIR_ALUMINIUM,
            cheat=AIR_ALUMINIUM,
            belly=AIR_ALUMINIUM,
            fin=AIR_ALUMINIUM,
            gloss=0.7,
        )
        primed = Livery(
            crown=AIR_PRIMER, cheat=AIR_PRIMER, belly=AIR_PRIMER, fin=AIR_PRIMER, gloss=0.3
        )
        for x0, x1, livery in ((-13.0, -4.5, primed), (-3.0, 5.0, bare), (6.5, 13.0, bare)):
            for x in (x0 + 1.5, x1 - 1.5):
                _air_cradle(p, line, x, 2.4, 0.75)
            for group in _air_section(TURBOPROP, line, x0, x1, livery):
                _air_show(p, group)

    _air_assembly_hall(p, *hall, teeth=3, door=(6.0, 20.0, 6.0), within=on_line)
    for group in bowser:
        _air_show(p, group)
    _air_aircraft(p, *out)
    for group in tug:
        _air_show(p, group)
    _air_windsock(p, 47, 9, 20)
    return p.sprite()


JET_LIVERY = Livery(
    crown=AIR_LIVERY_WHITE,
    cheat=AIR_SKY_BLUE,
    belly=(208, 214, 222),
    fin=AIR_DEEP_BLUE,
    wing=(200, 206, 214),
    engine=(236, 238, 242),
    gloss=0.6,
)

AIR_PALE_PANEL: RGB = (226, 230, 236)


def _air_strip(
    p: Painter,
    edge: tuple[tuple[float, float], tuple[float, float]],
    near: float,
    far: float,
    surface: str = "asphalt",
) -> list[tuple[float, float]]:
    """A band of kerbed `surface` laid along the straight `edge` (u, v) from `near` to `far`
    metres in from it, kept to the works' ground; its outline."""
    (u0, v0), (u1, v1) = edge
    long = math.dist(edge[0], edge[1])
    nu, nv = -(v1 - v0) / long, (u1 - u0) / long
    if (22.5 - u0) * nu + (22.5 - v0) * nv < 0:
        nu, nv = -nu, -nv
    du, dv = (u1 - u0) / long, (v1 - v0) / long
    a = (u0 - du * 10 + nu * near, v0 - dv * 10 + nv * near)
    b = (u1 + du * 10 + nu * near, v1 + dv * 10 + nv * near)
    c = (u1 + du * 10 + nu * far, v1 + dv * 10 + nv * far)
    d = (u0 - du * 10 + nu * far, v0 - dv * 10 + nv * far)
    shape = _air_within([a, b, c, d], AIR_YARD_K)
    if shape:
        grounds.lay(p, [AIR_SITE.at(u, v) for u, v in shape], surface, kerb=True)
    return shape


def _air_runway(p: Painter, edge: tuple[tuple[float, float], tuple[float, float]]) -> None:
    """A stretch of runway along the works' front edge: dark asphalt with white side lines, a
    dashed centre line and the bars of a threshold at its end."""
    near, far = 3.2, 10.5
    _air_strip(p, edge, near, far)
    (u0, v0), (u1, v1) = edge
    long = math.dist(edge[0], edge[1])
    du, dv = (u1 - u0) / long, (v1 - v0) / long
    nu, nv = -dv, du
    if (22.5 - u0) * nu + (22.5 - v0) * nv < 0:
        nu, nv = -nu, -nv
    hexagon = _air_within([(-40, -40), (90, -40), (90, 90), (-40, 90)], AIR_YARD_K - 0.01)

    def line(off: float, t0: float, t1: float, wide: float) -> None:
        a = (u0 + du * t0 + nu * off, v0 + dv * t0 + nv * off)
        b = (u0 + du * t1 + nu * off, v0 + dv * t1 + nv * off)
        seg = _air_segment_in(hexagon, a, b, 0.3)
        if seg:
            _bar(p, AIR_SITE.at(*seg[0]), AIR_SITE.at(*seg[1]), wide * METRE, AIR_LINE_WHITE)

    for off in (near + 0.6, far - 0.6):
        line(off, -5, long + 5, 0.3)
    t = 9.0
    while t < long + 4:
        line((near + far) / 2, t, t + 3.0, 0.3)
        t += 5.5
    for k in range(6):
        off = near + 1.6 + (far - near - 3.2) * k / 5
        line(off, 1.0, 6.0, 0.7)


def mega_plane_factory() -> Sprite:
    """A great aircraft works of the jet age filling its cell: a towering final assembly hall
    under a curved roof, white with a sky-blue band, its doors pushed aside on a jet airliner
    being finished among yellow work stands; two more jets on the apron, one with its stair and
    tug, the other filling from a tanker; a control tower with a wide glass cab, a pair of white
    fuel tanks, and a stretch of runway along the front."""
    p = Painter(72, 92, (36, 66))
    hexagon = _air_hexagon()
    outline = [AIR_SITE.at(u, v) for u, v in _air_hexagon(AIR_FOOT_K)]
    apron = _air_apron(p, (1.4, 2.4, 1.4, 7.4, 2.4, 1.4), seed=2)
    _air_runway(p, (hexagon[3], hexagon[4]))
    hall = Hangar(
        -5.5,
        37.5,
        27,
        48,
        18,
        4.5,
        14.5,
        beam=3.0,
        skin=AIR_PALE_PANEL,
        leaf=(214, 222, 232),
        leaves=5,
        band=AIR_SKY_BLUE,
        offices=2,
        sign=8,
    )
    for u0, v0, u1, v1 in ((10.9, 27, 10.9, 6), (34, 18, 34, 6)):
        _bar(p, AIR_SITE.at(u0, v0), AIR_SITE.at(u1, v1), 0.3 * METRE, AIR_LINE_YELLOW)
    for (cu, cv), r, a0, a1 in (
        ((24, 10), 9, 150, 230),
        ((6, 18), 6, 260, 330),
        ((40, 20), 7, 180, 260),
    ):
        _air_arc_mark(p, (cu, cv), r, a0, a1, 0.3, AIR_TYRE_MARK, apron)
        _air_arc_mark(p, (cu + 0.5, cv + 0.6), r, a0 + 5, a1 - 10, 0.25, AIR_TYRE_MARK, apron)
    for u, v, r in ((20, 14, 1.8), (36, 9, 1.4), (8, 8, 1.2), (28, 22, 1.5)):
        _air_stain(p, u, v, r)
    inside = (JET, AirPose(16, 32.5, -90, 2.9), JET_LIVERY)
    jet = (JET, AirPose(24, 9.5, -22, 2.9), JET_LIVERY)
    stairs = _air_stairs(_air_beside(jet[1], 10.6, -5.5, 90), 3.6)
    tug = _air_tug(_air_beside(jet[1], 20.2, 0, 180))
    tanker = _air_tanker(AirPose(3, 7, 20, 0))
    tower_at = (47, 29.5)
    ops = (41.5, 51, 21.5, 33.5)
    tanks = ((-4.6, 13.5, 3.0), (-5.0, 21.0, 2.6))
    _air_shadows(
        p,
        outline,
        [
            hall.outline(),
            [(u, v, z) for u in ops[:2] for v in ops[2:] for z in (0, 7)],
            [
                (tower_at[0] + dx, tower_at[1] + dy, z)
                for dx in (-2, 2)
                for dy in (-2, 2)
                for z in (0, 33)
            ],
            *[
                [(u + dx, v + dy, z) for dx in (-r, r) for dy in (-r, r) for z in (0, 9)]
                for u, v, r in tanks
            ],
        ],
        [_air_parts(*jet), _air_parts(*inside), *stairs, *tug, *tanker],
    )

    def within() -> None:
        _air_aircraft(p, *inside, keep=lambda q: q[1] - hall.v0)

    for u, v, r in tanks:
        _air_fuel_tank(p, u, v, r, 8.5)
    _air_hangar(p, hall, within)
    _air_aircraft(p, *inside, keep=lambda q: hall.v0 - q[1])
    _air_ops_block(p, *ops)
    _air_tower(p, *tower_at, 26)
    for group in tanker:
        _air_show(p, group)
    _air_aircraft(p, *jet)
    for group in stairs:
        _air_show(p, group)
    for group in tug:
        _air_show(p, group)
    return p.sprite()


AIR_HAZARD_YELLOW: RGB = (232, 190, 48)


def _air_ops_block(p: Painter, u0: float, u1: float, v0: float, v1: float) -> None:
    """A low flight operations block at the foot of the tower: two storeys of white panels with
    long dark windows, a blue band and a flat roof with plant on it."""
    high = 7.0
    lit, side = _air_box(p, u0, u1, v0, v1, 0, high, AIR_PALE_PANEL, (150, 152, 156))
    for face, long in ((lit, u1 - u0), (side, v1 - v0)):
        _pane(p, face, 0, long, 0, 0.6, AIR_PLINTH_GREY)
        for z0 in (1.2, 4.3):
            _pane(p, face, 0.4, long - 0.4, z0, z0 + 1.6, (60, 80, 104))
            for t in _air_steps(0.4, long - 0.4, max(2, round((long - 0.8) / 1.5))):
                _rod(p, face, (t, z0), (t, z0 + 1.6), 0.09, (220, 224, 230))
        _pane(p, face, 0, long, high - 0.9, high - 0.2, AIR_SKY_BLUE)
        _ledge(p, face, -0.05, long + 0.05, high + 0.15, 0.1, 0.3, (236, 238, 240))
    _pane(p, lit, (u1 - u0) / 2 - 1.2, (u1 - u0) / 2 + 1.2, 0, 2.6, (50, 64, 84))
    _ledge(p, lit, (u1 - u0) / 2 - 2.0, (u1 - u0) / 2 + 2.0, 3.0, 1.6, 0.25, (236, 238, 240))
    for cu, cv in ((u0 + 2.0, v1 - 2.5), (u0 + 4.5, v1 - 2.5)):
        _air_show(
            p, _air_block(cu - 0.9, cu + 0.9, cv - 0.9, cv + 0.9, high, high + 1.2, (176, 180, 186))
        )
