"""The appliance factory, small, big and mega, modelled in metres like the homes (parts.METRE): a
streamline-moderne works of the 1930s to the 1950s in white render, its long front banded with
black steel windows that run round its rounded corners, thin jade speed lines along its parapet,
a stepped entrance tower dressed in jade and red faience, and behind it white assembly halls
under sawtooth roofs of north lights.

What tells it from every other works is what it sends out, at its true size: white enamel
refrigerators with rounded tops and chrome handles, washing machines with round windows and
cookers, standing on its dispatch dock and roped on its lorries, most of them in open crates of
pale deal.

The small one is a modest moderne works: a two-storey front with a rounded corner and a stepped
entrance bay, one sawtooth hall behind, a dock under a rounded canopy and a lorry loading at it.
The big one has a long three-storey front rounded at both ends with a stepped tower at its middle,
a great sawtooth hall, a press shop with its coils of sheet steel, and two lorries at the dock.
The mega one fills its whole cell: a grand front 38 m long with a tall stepped tower and two
rounded stair towers glazed from top to bottom, a forecourt with a fountain, flower beds, hedges
and limes, a field of sawtooth halls, a press shop, a water tower and a boiler house with a tall
white chimney ringed in jade, and a dispatch warehouse whose yard is full of lorries."""

import math
import random
from collections.abc import Callable, Sequence
from itertools import pairwise

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from railroads.ui.pixel.art.arms_and_rails import (
    Local,
    Vec,
    _block,
    _clip,
    _cylinder,
    _face,
    _rod3,
    _seen_through,
    _straight,
)
from railroads.ui.pixel.art.grounds import lay_ground
from railroads.ui.pixel.art.homes import (
    SHADED,
    Face,
    Frame,
    Round,
    _hall,
    _ledge,
    _pane,
    _rod,
    _round_band,
)
from railroads.ui.pixel.art.painter import LEAVES, RGB, TRUNK, Painter, Sprite, shade
from railroads.ui.pixel.art.parts import METRE, SCALE, _bar

type ApplGround = tuple[float, float, float, float]

M = METRE

APPL_RENDER: RGB = (234, 232, 222)
APPL_HALL: RGB = (226, 224, 214)
APPL_COPING: RGB = (220, 218, 208)
APPL_PLINTH: RGB = (58, 60, 62)
APPL_GLASS: RGB = (56, 68, 82)
APPL_FRAME: RGB = (28, 30, 32)
APPL_GLEAM: RGB = (128, 150, 168)
APPL_JADE: RGB = (62, 140, 118)
APPL_JADE_DARK: RGB = (40, 102, 86)
APPL_RED: RGB = (176, 62, 50)
APPL_FELT: RGB = (112, 110, 106)
APPL_SHEET: RGB = (150, 152, 150)
APPL_NORTH_LIGHT: RGB = (160, 184, 196)
APPL_DOOR: RGB = (122, 130, 126)
APPL_DARK: RGB = (34, 32, 36)
APPL_ENAMEL: RGB = (246, 246, 242)
APPL_CHROME: RGB = (188, 196, 206)
APPL_PORTHOLE: RGB = (70, 92, 112)
APPL_DEAL: RGB = (204, 168, 116)
APPL_STEEL: RGB = (150, 156, 164)
APPL_TYRE: RGB = (36, 36, 38)
APPL_CHASSIS: RGB = (40, 40, 44)
APPL_SKIN: RGB = (226, 184, 152)
APPL_SOIL: RGB = (88, 70, 50)
APPL_FOLIAGE: RGB = (58, 104, 46)
APPL_HEDGE: RGB = (52, 92, 44)
APPL_GERANIUM: RGB = (214, 46, 50)
APPL_SHADOW: RGB = (20, 18, 30)
APPL_SMOKE: RGB = (206, 206, 208)

APPL_BROWN_COAT: RGB = (128, 96, 62)
APPL_OVERALLS: RGB = (58, 80, 120)
APPL_WHITE_COAT: RGB = (230, 228, 220)
APPL_LORRIES: tuple[tuple[RGB, RGB], ...] = (
    ((122, 42, 44), (226, 214, 182)),
    ((48, 86, 64), (222, 212, 178)),
    ((40, 60, 100), (218, 212, 196)),
    ((132, 104, 52), (230, 220, 190)),
)


# The frame, the ground and shadows.


def _appl_frame(
    width: float, height: float, anchor: tuple[float, float], centre: tuple[float, float]
) -> tuple[Painter, Frame]:
    """A painter `width` by `height` and the frame of metres on it with `centre` (u, v) on its
    anchor."""
    p = Painter(width, height, anchor)
    cu, cv = centre
    return p, Frame(-(cu + cv) * M, -(cu - cv) * M / 2)


def _appl_shade(p: Painter, f: Frame, corners: Sequence[tuple[float, float]], alpha: float) -> None:
    """A soft shadow over the ground inside `corners` (u, v), `alpha` deep, its edge blurred."""
    mask = Image.new("L", p.image.size, 0)
    ImageDraw.Draw(mask).polygon(p._at([f.at(u, v) for u, v in corners]), fill=round(255 * alpha))
    overlay = Image.new("RGBA", p.image.size, APPL_SHADOW)
    overlay.putalpha(mask.filter(ImageFilter.GaussianBlur(0.5 * M * p._k)))
    p.image.alpha_composite(overlay)


def _appl_cast(p: Painter, f: Frame, ground: ApplGround, high: float, alpha: float = 0.32) -> None:
    """The shadow a block on `ground`, `high` metres tall, casts on the ground to its right under
    the light from the top left."""
    _, u1, v0, v1 = ground
    reach = min(4.0, high * 0.35)
    _appl_shade(
        p,
        f,
        [(u1 - 0.2, v0 + 0.2), (u1 + reach, v0 + reach * 0.4), (u1 + reach, v1), (u1 - 0.2, v1)],
        alpha,
    )


# Rounded blocks: the plan with its corners rounded, its seen outline and its flat roof.


def _appl_plan(
    ground: ApplGround, radii: tuple[float, float, float, float]
) -> list[tuple[float, float]]:
    """The outline of a block's plan on `ground` (u0, u1, v0, v1), from its left end round, its
    left front, front right, back right and back left corners rounded by `radii`."""
    u0, u1, v0, v1 = ground
    rl, rf, rb, rk = radii
    points: list[tuple[float, float]] = []
    for cu, cv, a0, r in (
        (u0 + rl, v0 + rl, math.pi, rl),
        (u1 - rf, v0 + rf, 1.5 * math.pi, rf),
        (u1 - rb, v1 - rb, 0.0, rb),
        (u0 + rk, v1 - rk, 0.5 * math.pi, rk),
    ):
        steps = 6 if r > 0 else 1
        points += [
            (
                cu + r * math.cos(a0 + math.pi / 2 * k / steps),
                cv + r * math.sin(a0 + math.pi / 2 * k / steps),
            )
            for k in range(steps + 1)
        ]
    return points


def _appl_outline(ground: ApplGround, radii: tuple[float, float, float, float]) -> Round:
    """The seen outline of a block on `ground` with its corners rounded by `radii` (_appl_plan):
    the pieces of it facing the viewer, each as bright as it faces the light."""
    outline = _appl_plan(ground, radii)
    pieces = []
    along = 0.0
    for a, b in pairwise(outline):
        long = math.dist(a, b)
        if long < 1e-6:
            continue
        nu, nv = (b[1] - a[1]) / long, -(b[0] - a[0]) / long
        if nu - nv <= 0.05:
            continue
        turn = math.atan2(nu, -nv)
        tone = 1.0 - (1 - SHADED) * min(1.0, max(-0.2, turn / (math.pi / 2)))
        if turn > math.pi / 2:
            tone = SHADED - 0.1 * (turn - math.pi / 2) / (math.pi / 4)
        pieces.append((a, b, tone, along))
        along += long
    return Round(tuple(pieces))


def _appl_inset(
    ground: ApplGround, radii: tuple[float, float, float, float], t: float
) -> tuple[ApplGround, tuple[float, float, float, float]]:
    u0, u1, v0, v1 = ground
    rl, rf, rb, rk = (max(0.0, r - t) for r in radii)
    return (u0 + t, u1 - t, v0 + t, v1 - t), (rl, rf, rb, rk)


def _appl_flat_roof(
    p: Painter,
    f: Frame,
    ground: ApplGround,
    radii: tuple[float, float, float, float],
    z: float,
    felt: RGB = APPL_FELT,
    parapet: float = 0.55,
    seed: int = 0,
) -> None:
    """The flat roof of a block on `ground` whose walls stop at `z`: a coping of render round its
    edge, the inner faces of the far parapets and the felt sunk `parapet` under them, laid in
    strips of different weathering."""
    t = 0.3
    p.polygon([f.at(u, v, z) for u, v in _appl_plan(ground, radii)], shade(APPL_COPING, 1.04))
    inner_ground, inner_radii = _appl_inset(ground, radii, t)
    inner = _appl_plan(inner_ground, inner_radii)
    window = [f.at(u, v, z) for u, v in inner]
    p.polygon(window, shade(APPL_COPING, 0.7))
    rng = random.Random(seed)
    low = z - parapet
    with _seen_through(p, window):
        p.polygon([f.at(u, v, low) for u, v in inner], felt)
        u0, u1, v0, v1 = inner_ground
        u = u0
        while u < u1:
            wide = rng.uniform(0.9, 1.1)
            tone = rng.choice((0.93, 0.97, 1.03, 1.06))
            p.polygon(
                [
                    f.at(u, v0, low),
                    f.at(u + wide, v0, low),
                    f.at(u + wide, v1, low),
                    f.at(u, v1, low),
                ],
                shade(felt, tone),
            )
            u += wide


def _appl_block(
    p: Painter,
    f: Frame,
    ground: ApplGround,
    z0: float,
    z1: float,
    radii: tuple[float, float, float, float],
    wall: RGB = APPL_RENDER,
    plinth: float = 0.55,
) -> Round:
    """A block of white render with rounded corners on `ground` from `z0` up to `z1`, standing on a
    plinth of dark faience `plinth` high; returns its seen outline."""
    rnd = _appl_outline(ground, radii)
    _round_band(p, f, rnd, z0, z1, wall)
    if plinth > 0:
        _round_band(p, f, rnd, z0, z0 + plinth, APPL_PLINTH, 0.04)
        _round_band(p, f, rnd, z0 + plinth, z0 + plinth + 0.08, shade(APPL_PLINTH, 1.6), 0.04)
    return rnd


def _appl_ribbon(
    p: Painter,
    f: Frame,
    rnd: Round,
    a0: float,
    a1: float,
    z0: float,
    z1: float,
    bay: float = 1.0,
) -> None:
    """A band of steel windows round a rounded block from `a0` to `a1` along its seen outline and
    from `z0` up to `z1`: dark glass catching the sky near its top, slim black mullions every
    `bay` metres and a transom, a thin sill of render under it and an eyebrow over it."""
    _round_band(p, f, rnd, z0 - 0.06, z1 + 0.06, APPL_FRAME, 0.01, a0 - 0.06, a1 + 0.06)
    _round_band(p, f, rnd, z0, z1, APPL_GLASS, 0.02, a0, a1)
    _round_band(p, f, rnd, z1 - (z1 - z0) * 0.38, z1, shade(APPL_GLASS, 1.32), 0.02, a0, a1)
    count = max(1, round((a1 - a0) / bay))
    for k in range(count + 1):
        a = a0 + (a1 - a0) * k / count
        u, v, tone = rnd.at(a, 0.03)
        _bar(p, f.at(u, v, z0), f.at(u, v, z1), 0.06 * M, shade(APPL_FRAME, tone))
        if k < count and k % 3 == 1:
            b = a0 + (a1 - a0) * (k + 0.75) / count
            ub, vb, _ = rnd.at(b, 0.03)
            gleam = [f.at(u, v, z1 - 0.1), f.at(ub, vb, z1 - 0.1), f.at(u, v, z0 + 0.4)]
            p.polygon(gleam, shade(APPL_GLEAM, tone))
    _round_band(
        p, f, rnd, z0 + (z1 - z0) * 0.6, z0 + (z1 - z0) * 0.6 + 0.05, APPL_FRAME, 0.03, a0, a1
    )
    _round_band(p, f, rnd, z0 - 0.2, z0 - 0.06, shade(APPL_COPING, 1.06), 0.1, a0 - 0.1, a1 + 0.1)
    _round_band(p, f, rnd, z1 + 0.06, z1 + 0.2, shade(APPL_COPING, 0.9), 0.12, a0 - 0.15, a1 + 0.15)


def _appl_speed_lines(
    p: Painter, f: Frame, rnd: Round, a0: float, a1: float, z: float, colour: RGB = APPL_JADE
) -> None:
    """Three thin lines of faience running round a block just under its coping, the speed lines
    of the streamline style."""
    for k in range(3):
        lift = z - 0.25 - 0.32 * k
        _round_band(p, f, rnd, lift - 0.13, lift, colour, 0.03, a0, a1)


def _appl_streaks(p: Painter, f: Frame, rnd: Round, z0: float, z1: float, seed: int) -> None:
    """Faint streaks of grime washed down the render from `z1` towards `z0`."""
    rng = random.Random(seed)
    length = rnd.length
    for _ in range(int(length / 1.6)):
        a = rng.uniform(0.3, length - 0.3)
        u, v, _ = rnd.at(a, 0.02)
        top = rng.uniform(z1 - 0.3, z1)
        bottom = top - rng.uniform(0.8, 2.0)
        x0, y0 = f.at(u, v, top)
        x1, y1 = f.at(u, v, max(z0, bottom))
        w = rng.uniform(0.12, 0.3) * M
        p.glaze(
            [(x0 - w, y0), (x0 + w, y0), (x1 + w * 0.4, y1), (x1 - w * 0.4, y1)], (90, 86, 74), 0.1
        )


# Halls.


def _appl_sawtooth(
    p: Painter,
    f: Frame,
    u: tuple[float, float],
    v: tuple[float, float],
    teeth: int,
    wall_z: float,
    rise: float,
    wall: RGB = APPL_HALL,
    seed: int = 0,
) -> list[Face]:
    """An assembly hall from `u[0]` to `u[1]` and `v[0]` back to `v[1]`, its walls of render
    `wall_z` high under a roof of `teeth` north lights: each a band of glazing in steel bars
    facing the viewer and a slope of grey sheeting falling away behind it, the last ending in the
    back wall. Its end walls show the saw teeth. Returns its lit and shaded walls."""
    u0, u1 = u
    v0, v1 = v
    w = (v1 - v0) / teeth
    lit, side = _hall(p, f, (u0, u1, v0, v1), 0, wall_z, wall)
    rng = random.Random(seed)
    for k in reversed(range(teeth)):
        vk = v0 + k * w
        top = wall_z + rise
        slope = [(u0, vk, top), (u1, vk, top), (u1, vk + w, wall_z), (u0, vk + w, wall_z)]
        _face(p, f, slope, APPL_SHEET)
        uu = u0 + 0.6
        while uu < u1 - 0.3:
            _rod3(
                p,
                f,
                (uu, vk + 0.05, top - 0.03),
                (uu, vk + w - 0.05, wall_z + 0.02),
                0.04,
                shade(APPL_SHEET, 0.84),
            )
            uu += 0.9
        gable = [(u1, vk, wall_z), (u1, vk + w, wall_z), (u1, vk, top)]
        _face(p, f, gable, wall)
        _appl_flat(
            p,
            f,
            [
                (u1 + 0.02, vk + 0.15, wall_z + 0.2),
                (u1 + 0.02, vk + w * 0.55, wall_z + 0.2),
                (u1 + 0.02, vk + 0.15, top - 0.35),
            ],
            shade(APPL_GLASS, 0.78),
        )
        glass = [(u0, vk, wall_z), (u1, vk, wall_z), (u1, vk, top), (u0, vk, top)]
        _appl_flat(p, f, glass, APPL_NORTH_LIGHT)
        _appl_flat(
            p,
            f,
            [
                (u0, vk, top - rise * 0.45),
                (u1, vk, top - rise * 0.45),
                (u1, vk, top),
                (u0, vk, top),
            ],
            shade(APPL_NORTH_LIGHT, 1.08),
        )
        uu = u0
        while uu <= u1 + 1e-6:
            _rod3(p, f, (uu, vk - 0.02, wall_z), (uu, vk - 0.02, top), 0.06, (70, 76, 80))
            uu += 1.2
        _rod3(
            p,
            f,
            (u0, vk - 0.02, wall_z + rise * 0.5),
            (u1, vk - 0.02, wall_z + rise * 0.5),
            0.05,
            (70, 76, 80),
        )
        for _ in range(int((u1 - u0) / 6)):
            ug = rng.uniform(u0 + 0.5, u1 - 2.0)
            _appl_flat(
                p,
                f,
                [
                    (ug, vk - 0.02, wall_z + 0.2),
                    (ug + 1.2, vk - 0.02, top - 0.1),
                    (ug + 0.6, vk - 0.02, wall_z + 0.2),
                ],
                shade(APPL_NORTH_LIGHT, 1.14),
            )
        _rod3(
            p,
            f,
            (u0, vk - 0.05, top + 0.05),
            (u1, vk - 0.05, top + 0.05),
            0.12,
            shade(APPL_COPING, 0.95),
        )
    _ledge(p, lit, -0.05, u1 - u0 + 0.05, wall_z, 0.08, 0.2, APPL_COPING)
    return [lit, side]


def _appl_pitched(
    p: Painter,
    f: Frame,
    u: tuple[float, float],
    v: tuple[float, float],
    wall_z: float,
    rise: float,
    wall: RGB = APPL_HALL,
    monitor: bool = True,
) -> tuple[Face, Face]:
    """A tall shop from `u[0]` to `u[1]` and `v[0]` back to `v[1]` under a shallow pitched roof of
    grey sheeting with its ridge along u and, if `monitor`, a glazed monitor along the ridge.
    Returns its lit and shaded walls."""
    u0, u1 = u
    v0, v1 = v
    vm = (v0 + v1) / 2
    lit, side = _hall(p, f, (u0, u1, v0, v1), 0, wall_z, wall)
    back = [(u0, vm, wall_z + rise), (u1, vm, wall_z + rise), (u1, v1, wall_z), (u0, v1, wall_z)]
    _face(p, f, back, APPL_SHEET)
    front = [(u0, v0, wall_z), (u1, v0, wall_z), (u1, vm, wall_z + rise), (u0, vm, wall_z + rise)]
    _face(p, f, front, APPL_SHEET)
    uu = u0 + 0.6
    while uu < u1 - 0.3:
        _rod3(
            p,
            f,
            (uu, v0 + 0.05, wall_z + 0.03),
            (uu, vm - 0.05, wall_z + rise - 0.03),
            0.04,
            shade(APPL_SHEET, 0.86),
        )
        uu += 0.9
    _face(p, f, [(u1, v0, wall_z), (u1, v1, wall_z), (u1, vm, wall_z + rise)], wall)
    if monitor:
        mw, mh = (v1 - v0) * 0.16, 1.3
        z = wall_z + rise * (1 - mw / (vm - v0))
        mu0, mu1 = u0 + 1.5, u1 - 1.5
        _face(
            p,
            f,
            [(mu0, vm - mw, z), (mu1, vm - mw, z), (mu1, vm - mw, z + mh), (mu0, vm - mw, z + mh)],
            APPL_NORTH_LIGHT,
        )
        uu = mu0
        while uu <= mu1 + 1e-6:
            _rod3(p, f, (uu, vm - mw - 0.02, z), (uu, vm - mw - 0.02, z + mh), 0.06, (70, 76, 80))
            uu += 1.1
        _face(
            p,
            f,
            [(mu1, vm - mw, z), (mu1, vm + mw, z), (mu1, vm + mw, z + mh), (mu1, vm - mw, z + mh)],
            wall,
        )
        _face(
            p,
            f,
            [
                (mu0 - 0.2, vm - mw - 0.25, z + mh),
                (mu1 + 0.2, vm - mw - 0.25, z + mh),
                (mu1 + 0.2, vm + mw + 0.25, z + mh),
                (mu0 - 0.2, vm + mw + 0.25, z + mh),
            ],
            shade(APPL_SHEET, 0.95),
        )
    return lit, side


def _appl_flat(p: Painter, f: Frame, points: list[Vec], colour: RGB) -> None:
    p.polygon([f.at(*q) for q in points], colour)


def _appl_band(
    p: Painter, face: Face, s0: float, s1: float, z0: float, z1: float, bay: float = 1.2
) -> None:
    """A band of steel windows on a plain wall: dark glass, black mullions every `bay` metres and
    a thin sill."""
    _pane(p, face, s0 - 0.06, s1 + 0.06, z0 - 0.06, z1 + 0.06, APPL_FRAME)
    _pane(p, face, s0, s1, z0, z1, APPL_GLASS)
    _pane(p, face, s0, s1, z1 - (z1 - z0) * 0.4, z1, shade(APPL_GLASS, 1.3))
    count = max(1, round((s1 - s0) / bay))
    for k in range(1, count):
        s = s0 + (s1 - s0) * k / count
        _rod(p, face, (s, z0), (s, z1), 0.06, APPL_FRAME)
    _ledge(p, face, s0 - 0.1, s1 + 0.1, z0 - 0.06, 0.1, 0.12, APPL_COPING)


def _appl_roller_door(
    p: Painter, face: Face, s0: float, s1: float, z0: float, z1: float, open_to: float | None = None
) -> None:
    """A steel roller door from `s0` to `s1` along a wall and `z0` up to `z1`, in grey-green slats,
    rolled up to `open_to` if given over a dark doorway with white goods inside."""
    _pane(p, face, s0 - 0.12, s1 + 0.12, z0, z1 + 0.15, shade(APPL_COPING, 0.82))
    _pane(p, face, s0, s1, z0, z1, APPL_DOOR)
    z = z0 + 0.25
    while z < z1:
        _rod(p, face, (s0, z), (s1, z), 0.04, shade(APPL_DOOR, 0.78))
        z += 0.25
    if open_to is not None:
        _pane(p, face, s0, s1, z0, open_to, APPL_DARK)
        _pane(p, face, s0, s1, open_to - 0.4, open_to, shade(APPL_DARK, 1.5))
        for s in np.arange(s0 + 0.25, s1 - 0.6, 0.9):
            _pane(
                p, face, s, s + 0.6, z0, z0 + min(1.5, open_to - z0 - 0.3), shade(APPL_ENAMEL, 0.42)
            )
        _pane(p, face, s0, s1, open_to - 0.08, open_to + 0.06, shade(APPL_DOOR, 0.7))


# White goods, crates and coils.


def _appl_fridge(
    p: Painter, f: Frame, at: Local, a: float, s: float, z: float = 0.0, crated: bool = False
) -> None:
    """A refrigerator of white enamel standing at (a, s, z) in local metres, 0.7 m wide and 1.55 m
    tall, its top rounded over, a chrome handle on its door facing the viewer; in an open crate
    of pale deal slats if `crated`."""
    w, d, h = 0.7, 0.66, 1.55
    _block(
        p,
        f,
        at,
        (a, a + w),
        (s - d / 2, s + d / 2),
        (z, z + h - 0.06),
        APPL_ENAMEL,
        APPL_ENAMEL,
        0.84,
    )
    _block(
        p,
        f,
        at,
        (a + 0.04, a + w - 0.04),
        (s - d / 2 + 0.04, s + d / 2 - 0.04),
        (z + h - 0.06, z + h),
        APPL_ENAMEL,
        APPL_ENAMEL,
        None,
    )
    door = s + d / 2 + 0.01
    _rod3(
        p,
        f,
        at(a + 0.04, door, z + 1.08),
        at(a + w - 0.04, door, z + 1.08),
        0.025,
        shade(APPL_ENAMEL, 0.72),
    )
    _rod3(
        p,
        f,
        at(a + w - 0.12, door + 0.02, z + 0.78),
        at(a + w - 0.12, door + 0.02, z + 1.02),
        0.07,
        APPL_CHROME,
    )
    _rod3(p, f, at(a + 0.1, door, z + 0.06), at(a + w - 0.1, door, z + 0.06), 0.05, (70, 72, 76))
    if crated:
        _appl_crate(
            p,
            f,
            at,
            (a - 0.04, a + w + 0.04),
            (s - d / 2 - 0.04, s + d / 2 + 0.04),
            (z, z + h + 0.04),
        )


def _appl_washer(
    p: Painter, f: Frame, at: Local, a: float, s: float, z: float = 0.0, crated: bool = False
) -> None:
    """A washing machine of white enamel standing at (a, s, z), 0.62 m wide and 0.9 m tall, a round
    window ringed in chrome on its front facing the viewer and a panel of knobs over it."""
    w, d, h = 0.62, 0.6, 0.9
    _block(p, f, at, (a, a + w), (s - d / 2, s + d / 2), (z, z + h), APPL_ENAMEL, APPL_ENAMEL, 0.84)
    door = s + d / 2 + 0.01
    ca, cz = a + w / 2, z + 0.42
    rim = [
        at(ca + 0.22 * math.cos(t), door, cz + 0.22 * math.sin(t))
        for t in np.linspace(0, 2 * math.pi, 13)[:-1]
    ]
    p.polygon([f.at(*q) for q in rim], APPL_CHROME)
    glass = [
        at(ca + 0.16 * math.cos(t), door + 0.01, cz + 0.16 * math.sin(t))
        for t in np.linspace(0, 2 * math.pi, 13)[:-1]
    ]
    p.polygon([f.at(*q) for q in glass], APPL_PORTHOLE)
    _rod3(
        p,
        f,
        at(ca - 0.08, door + 0.02, cz + 0.06),
        at(ca - 0.02, door + 0.02, cz + 0.12),
        0.04,
        shade(APPL_PORTHOLE, 1.8),
    )
    _rod3(
        p,
        f,
        at(a + 0.05, door, z + h - 0.14),
        at(a + w - 0.05, door, z + h - 0.14),
        0.1,
        shade(APPL_ENAMEL, 0.86),
    )
    if crated:
        _appl_crate(
            p,
            f,
            at,
            (a - 0.04, a + w + 0.04),
            (s - d / 2 - 0.04, s + d / 2 + 0.04),
            (z, z + h + 0.04),
        )


def _appl_cooker(p: Painter, f: Frame, at: Local, a: float, s: float, z: float = 0.0) -> None:
    """A cooker of white enamel at (a, s, z), 0.55 m wide and 0.9 m to its hob, with a dark oven
    door window, a black hob with two rings and a splashback standing up behind it."""
    w, d, h = 0.55, 0.58, 0.9
    _block(
        p, f, at, (a, a + w), (s - d / 2, s + d / 2), (z, z + h), APPL_ENAMEL, (48, 48, 50), 0.84
    )
    _block(
        p,
        f,
        at,
        (a, a + w),
        (s - d / 2, s - d / 2 + 0.06),
        (z + h, z + h + 0.4),
        APPL_ENAMEL,
        APPL_ENAMEL,
        0.84,
    )
    door = s + d / 2 + 0.01
    _appl_flat(
        p,
        f,
        [
            at(a + 0.1, door, z + 0.2),
            at(a + w - 0.1, door, z + 0.2),
            at(a + w - 0.1, door, z + 0.55),
            at(a + 0.1, door, z + 0.55),
        ],
        (54, 52, 56),
    )
    _rod3(
        p,
        f,
        at(a + 0.08, door + 0.02, z + 0.62),
        at(a + w - 0.08, door + 0.02, z + 0.62),
        0.04,
        APPL_CHROME,
    )
    for ra in (0.17, 0.38):
        x, y = f.at(*at(a + ra, s + 0.08, z + h + 0.01))
        q = 0.09 * M
        p.blob(x - q, y - q * 0.5, x + q, y + q * 0.5, (90, 90, 94))


def _appl_crate(
    p: Painter,
    f: Frame,
    at: Local,
    a: tuple[float, float],
    s: tuple[float, float],
    z: tuple[float, float],
) -> None:
    """The open slats of a deal crate round a box: a slat round its foot and one round its head
    on each face turned to the viewer, battens up its corners and two across its top."""
    (a0, a1), (s0, s1), (z0, z1) = a, s, z
    deal = APPL_DEAL
    for h in (z0 + 0.1, z1 - 0.1):
        _rod3(p, f, at(a0, s1, h), at(a1, s1, h), 0.13, shade(deal, 1.0))
        _rod3(p, f, at(a1, s0, h), at(a1, s1, h), 0.13, shade(deal, 0.8))
    for ca, cs, k in ((a0, s1, 1.0), (a1, s1, 0.9), (a1, s0, 0.8)):
        _rod3(p, f, at(ca, cs, z0), at(ca, cs, z1), 0.1, shade(deal, k * 0.92))
    for ca in (a0 + 0.12, a1 - 0.12):
        _rod3(p, f, at(ca, s0, z1), at(ca, s1, z1), 0.11, shade(deal, 1.08))


def _appl_carton(
    p: Painter, f: Frame, at: Local, a: float, s: float, z: float, size: tuple[float, float, float]
) -> None:
    """A brown carton of parts, taped across its top."""
    w, d, h = size
    card = (176, 142, 98)
    _block(p, f, at, (a, a + w), (s - d / 2, s + d / 2), (z, z + h), card, shade(card, 1.08), 0.8)
    _rod3(
        p,
        f,
        at(a + w / 2, s - d / 2, z + h),
        at(a + w / 2, s + d / 2, z + h),
        0.06,
        (210, 190, 150),
    )


def _appl_coil(
    p: Painter, f: Frame, u: float, v: float, r: float = 0.62, long: float = 1.2, z: float = 0.0
) -> None:
    """A coil of sheet steel lying on its side on timber skids, its axis running back along v, its
    end turned to the viewer showing the eye in its middle and the rings of its wraps."""
    for du in (-r * 0.6, r * 0.6):
        _block(
            p,
            f,
            _straight(u + du, v),
            (-0.12, 0.12),
            (-long - 0.05, 0.05),
            (z, z + 0.14),
            (120, 90, 60),
            (140, 106, 72),
            0.75,
        )
    centre = (u, v - 0.02, z + r + 0.1)
    _cylinder(
        p,
        f,
        (u, v + long, z + r + 0.1),
        (u, v, z + r + 0.1),
        r,
        APPL_STEEL,
        cap=shade(APPL_STEEL, 1.1),
        steps=18,
        gloss=0.18,
    )
    for rr, tone in ((r * 0.78, 0.92), (r * 0.56, 0.95)):
        ring = [
            (centre[0] + rr * math.cos(t), centre[1], centre[2] + rr * math.sin(t))
            for t in np.linspace(0, 2 * math.pi, 17)
        ]
        for q0, q1 in pairwise(ring):
            _rod3(p, f, q0, q1, 0.03, shade(APPL_STEEL, tone))
    eye = [
        (centre[0] + r * 0.3 * math.cos(t), centre[1] - 0.01, centre[2] + r * 0.3 * math.sin(t))
        for t in np.linspace(0, 2 * math.pi, 13)[:-1]
    ]
    p.polygon([f.at(*q) for q in eye], (46, 46, 50))


def _appl_sheets(p: Painter, f: Frame, u: float, v: float, count: int) -> None:
    """A stack of cut steel sheets on a pallet."""
    _block(
        p, f, _straight(u, v), (0, 2.0), (-0.6, 0.6), (0, 0.14), (120, 90, 60), (140, 106, 72), 0.75
    )
    for k in range(count):
        z = 0.14 + k * 0.05
        _block(
            p,
            f,
            _straight(u, v),
            (0.05, 1.95),
            (-0.55, 0.55),
            (z, z + 0.05),
            APPL_STEEL,
            shade(APPL_STEEL, 1.12 if k == count - 1 else 1.0),
            None,
        )


# Lorries and people.


def _appl_wheel(p: Painter, f: Frame, at: Local, a: float, s: float, r: float) -> None:
    """A lorry's wheel `r` round at `a` along, `s` out to the viewer: a black tyre, a painted
    steel wheel and its hub."""
    _cylinder(p, f, at(a, s - 0.28, r), at(a, s, r), r, APPL_TYRE, cap=APPL_TYRE, steps=14)
    disc = [
        at(a + r * 0.5 * math.cos(t), s + 0.01, r + r * 0.5 * math.sin(t))
        for t in np.linspace(0, 2 * math.pi, 11)[:-1]
    ]
    p.polygon([f.at(*q) for q in disc], (112, 38, 34))
    hub = [
        at(a + r * 0.18 * math.cos(t), s + 0.02, r + r * 0.18 * math.sin(t))
        for t in np.linspace(0, 2 * math.pi, 9)[:-1]
    ]
    p.polygon([f.at(*q) for q in hub], APPL_CHROME)


def _appl_lorry(
    p: Painter,
    f: Frame,
    at: Local,
    paint: tuple[RGB, RGB],
    load: Callable[[Local], None] | None = None,
    driver: bool = True,
) -> None:
    """A dropside lorry of the 1950s 7 m long in local metres `at`, its cab at the far end of `a`:
    a rounded cab and a long bonnet with swept wings in its colour, a chrome grille and round
    lamps, a flat bed with low dropsides in its second colour, and `load` stood on its bed."""
    cab, side = paint
    m = 1.0
    for a in (1.2,):
        _appl_wheel(p, f, at, a, -1.0, 0.48 * m)
    _appl_wheel(p, f, at, 5.65, -0.92, 0.46)
    _block(p, f, at, (0.0, 6.9), (-0.5, 0.5), (0.45, 0.72), APPL_CHASSIS, APPL_CHASSIS, 0.8)
    _block(
        p, f, at, (0.0, 4.6), (-1.15, 1.15), (0.8, 1.0), shade(side, 0.6), shade(side, 0.95), 0.78
    )
    for s_side in (-1.15, 1.15):
        _block(p, f, at, (0.0, 4.6), (s_side - 0.04, s_side + 0.04), (1.0, 1.45), side, side, 0.8)
    _block(p, f, at, (0.0, 0.08), (-1.15, 1.15), (1.0, 1.45), side, side, 0.8)
    _block(p, f, at, (4.52, 4.6), (-1.15, 1.15), (1.0, 2.1), shade(side, 0.9), side, 0.8)
    if load is not None:
        load(at)
    _block(p, f, at, (4.65, 5.9), (-1.05, 1.05), (0.8, 2.35), cab, cab, 0.72)
    _block(p, f, at, (4.72, 5.83), (-0.98, 0.98), (2.35, 2.52), cab, shade(cab, 1.12), None)
    screen = [at(5.9, -0.9, 1.75), at(5.9, 0.9, 1.75), at(5.9, 0.9, 2.28), at(5.9, -0.9, 2.28)]
    p.polygon([f.at(*q) for q in screen], (70, 88, 104))
    _rod3(p, f, at(5.91, 0.0, 1.75), at(5.91, 0.0, 2.28), 0.06, cab)
    window = [at(5.0, 1.06, 1.7), at(5.75, 1.06, 1.7), at(5.75, 1.06, 2.25), at(5.0, 1.06, 2.25)]
    p.polygon([f.at(*q) for q in window], (60, 76, 92))
    _rod3(p, f, at(4.95, 1.07, 1.62), at(4.95, 1.07, 0.95), 0.03, shade(cab, 0.7))
    _block(p, f, at, (5.9, 6.95), (-0.62, 0.62), (0.85, 1.6), cab, shade(cab, 1.1), 0.74)
    for s_side in (-1.0, 1.0):
        wing = [
            at(5.25 + 0.75 * math.cos(t), s_side, 0.5 + 0.75 * math.sin(t))
            for t in np.linspace(0.15, math.pi - 0.1, 9)
        ]
        for q0, q1 in pairwise(wing):
            _rod3(p, f, q0, q1, 0.16, shade(cab, 0.82 if s_side > 0 else 0.7))
    _block(
        p, f, at, (5.5, 6.95), (0.62, 1.02), (0.85, 1.05), shade(cab, 0.9), shade(cab, 1.05), None
    )
    _block(p, f, at, (6.95, 7.02), (-0.5, 0.5), (0.9, 1.55), APPL_CHROME, APPL_CHROME, 0.7)
    for k in range(5):
        s = -0.4 + k * 0.2
        _rod3(p, f, at(7.03, s, 0.95), at(7.03, s, 1.5), 0.04, shade(APPL_CHROME, 0.62))
    for s_lamp in (-0.82, 0.82):
        x, y = f.at(*at(7.0, s_lamp, 1.32))
        q = 0.15 * M
        p.ellipse(x - q, y - q, x + q, y + q, (236, 230, 200))
    _block(p, f, at, (6.95, 7.15), (-1.0, 1.0), (0.48, 0.62), APPL_CHROME, APPL_CHROME, 0.7)
    _appl_wheel(p, f, at, 1.2, 1.05, 0.48)
    _appl_wheel(p, f, at, 5.65, 0.98, 0.46)
    if driver:
        x, y = f.at(*at(5.4, 0.35, 1.72))
        p.blob(x - 0.14 * M, y - 0.3 * M, x + 0.14 * M, y, APPL_SKIN)
        p.blob(x - 0.17 * M, y - 0.36 * M, x + 0.17 * M, y - 0.22 * M, (60, 58, 56))


def _appl_person(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    coat: RGB,
    *,
    z: float = 0.0,
    legs: RGB = (52, 52, 60),
    cap: RGB | None = (60, 58, 56),
    arms: str = "",
) -> None:
    """Someone 1.75 m tall standing at (u, v, z): legs, a coat lit on its left, a face and a cap;
    with `arms` "push" held out before them, "lift" raised."""
    x, y = f.at(u, v, z)
    k = M
    _bar(p, (x - 0.1 * k, y), (x - 0.1 * k, y - 0.85 * k), 0.17 * k, shade(legs, 0.9))
    _bar(p, (x + 0.1 * k, y), (x + 0.1 * k, y - 0.85 * k), 0.17 * k, shade(legs, 0.72))
    body = [(-0.25, 0.8), (0.25, 0.8), (0.22, 1.48), (-0.22, 1.48)]
    p.polygon([(x + a * k, y - b * k) for a, b in body], coat)
    p.polygon(
        [(x + a * k, y - b * k) for a, b in [(0.06, 0.8), (0.25, 0.8), (0.22, 1.48), (0.06, 1.48)]],
        shade(coat, 0.76),
    )
    if arms == "push":
        _bar(
            p,
            (x - 0.15 * k, y - 1.38 * k),
            (x - 0.5 * k, y - 1.12 * k),
            0.11 * k,
            shade(coat, 0.92),
        )
        _bar(
            p,
            (x + 0.15 * k, y - 1.38 * k),
            (x + 0.35 * k, y - 1.05 * k),
            0.11 * k,
            shade(coat, 0.74),
        )
    elif arms == "lift":
        _bar(
            p,
            (x - 0.18 * k, y - 1.4 * k),
            (x - 0.35 * k, y - 1.95 * k),
            0.11 * k,
            shade(coat, 0.92),
        )
        _bar(
            p, (x + 0.18 * k, y - 1.4 * k), (x + 0.3 * k, y - 1.95 * k), 0.11 * k, shade(coat, 0.74)
        )
    p.blob(x - 0.13 * k, y - 1.76 * k, x + 0.13 * k, y - 1.46 * k, APPL_SKIN)
    if cap is not None:
        p.blob(x - 0.15 * k, y - 1.82 * k, x + 0.15 * k, y - 1.66 * k, cap)
    else:
        p.blob(x - 0.13 * k, y - 1.8 * k, x + 0.13 * k, y - 1.64 * k, (70, 52, 40))


def _appl_sack_truck(
    p: Painter, f: Frame, u: float, v: float, coat: RGB, washer: bool = True
) -> None:
    """A man wheeling a white good on a sack truck along u: the truck's two small wheels and
    handles, the good standing on its toe plate and the man behind it."""
    at = _straight(u, v)
    for s in (-0.25, 0.25):
        x, y = f.at(*at(0.0, s, 0.12))
        q = 0.13 * M
        p.ellipse(x - q, y - q, x + q, y + q, APPL_TYRE)
    _block(p, f, at, (0.0, 0.5), (-0.3, 0.3), (0.05, 0.1), (90, 90, 94), (110, 110, 114), None)
    if washer:
        _appl_washer(p, f, at, 0.0, 0.0, 0.1)
    else:
        _appl_fridge(p, f, at, 0.0, 0.0, 0.1)
    for s in (-0.28, 0.28):
        _rod3(p, f, at(-0.05, s, 0.1), at(-0.25, s, 1.25), 0.05, (50, 52, 56))
    _appl_person(p, f, u - 0.75, v, coat, arms="push")


# Plants.


def _appl_flower_bed(
    p: Painter, f: Frame, u0: float, u1: float, v0: float, v1: float, rng: random.Random
) -> None:
    """A bed of red geraniums in a kerb of render along a front."""
    _block(p, f, _straight(0, 0), (u0, u1), (-v1, -v0), (0, 0.18), APPL_COPING, APPL_SOIL, 0.8)
    for _ in range(int((u1 - u0) * (v1 - v0) * 3)):
        u, v = rng.uniform(u0 + 0.2, u1 - 0.2), rng.uniform(v0 + 0.15, v1 - 0.15)
        x, y = f.at(u, v, 0.2)
        r = rng.uniform(0.18, 0.26) * M
        p.blob(x - r, y - r * 1.2, x + r, y + r * 0.4, shade(APPL_FOLIAGE, rng.uniform(0.85, 1.15)))
    for _ in range(int((u1 - u0) * (v1 - v0) * 4)):
        u, v = rng.uniform(u0 + 0.2, u1 - 0.2), rng.uniform(v0 + 0.15, v1 - 0.15)
        x, y = f.at(u, v, 0.45)
        r = 0.08 * M
        p.blob(x - r, y - r, x + r, y + r, shade(APPL_GERANIUM, rng.uniform(0.9, 1.15)))


def _appl_hedge(
    p: Painter, f: Frame, u0: float, u1: float, v0: float, v1: float, high: float = 0.9
) -> None:
    """A low clipped hedge of box from (u0, v0) to (u1, v1) on the ground."""
    _block(
        p,
        f,
        _straight(0, 0),
        (u0, u1),
        (-v1, -v0),
        (0, high),
        APPL_HEDGE,
        shade(APPL_HEDGE, 1.25),
        0.8,
    )
    rng = random.Random(int(u0 * 7 + v0 * 13))
    for _ in range(int((u1 - u0 + v1 - v0) * 2.5)):
        u, v = rng.uniform(u0, u1), rng.uniform(v0, v1)
        x, y = f.at(u, v, high)
        r = 0.12 * M
        p.blob(
            x - r, y - r * 0.6, x + r, y + r * 0.6, shade(APPL_HEDGE, rng.choice((1.1, 1.35, 0.9)))
        )


def _appl_tree(p: Painter, f: Frame, u: float, v: float, tall: float, rng: random.Random) -> None:
    """A young lime with a clipped round crown, planted by the forecourt."""
    m = M
    x, y = f.at(u, v)
    p.blob(x - 0.9 * m, y - 0.3 * m, x + 1.3 * m, y + 0.4 * m, APPL_SHADOW, 60)
    _bar(p, (x, y), (x, y - tall * 0.55 * m), 0.16 * m, TRUNK)
    dark, mid, light = LEAVES[rng.randrange(len(LEAVES))]
    r = tall * 0.3
    cy = y - tall * 0.8 * m
    p.blob(x - r * m, cy - r * 1.05 * m, x + r * m, cy + r * 0.95 * m, dark)
    for dx, dy, k, tone in (
        (-0.3, -0.25, 0.6, mid),
        (0.25, -0.05, 0.55, mid),
        (-0.35, -0.5, 0.32, light),
        (0.05, -0.6, 0.3, light),
    ):
        p.blob(
            x + (dx - k) * r * m,
            cy + (dy - k) * r * m,
            x + (dx + k) * r * m,
            cy + (dy + k) * r * m,
            tone,
        )


# The parts of the front: a stepped tower, an entrance and a canopy.


def _appl_steps_up(
    p: Painter,
    f: Frame,
    ground: ApplGround,
    z0: float,
    z1: float,
    setbacks: Sequence[tuple[float, float]],
    jade: bool = True,
) -> list[tuple[Face, Face, ApplGround, float, float]]:
    """A tower of render on `ground` from `z0` to `z1`, stepping in `setbacks` (inset, rise) at
    its top like a ziggurat, each step capped in render over a band of jade faience. Returns each
    stage's lit and shaded walls, ground and heights, the shaft first."""
    stages = []
    ground_k, low, high = ground, z0, z1
    for k in range(len(setbacks) + 1):
        lit, side = _hall(p, f, ground_k, low, high, APPL_RENDER, shade(APPL_COPING, 1.04))
        u0, u1, v0, v1 = ground_k
        for face, long in ((lit, u1 - u0), (side, v1 - v0)):
            if jade:
                _pane(p, face, 0, long, high - 0.55, high - 0.3, APPL_JADE)
            _ledge(p, face, -0.06, long + 0.06, high, 0.1, 0.18, APPL_COPING)
        stages.append((lit, side, ground_k, low, high))
        if k < len(setbacks):
            inset, rise = setbacks[k]
            ground_k = (u0 + inset, u1 - inset, v0 + inset, v1 - inset)
            low, high = high, high + rise
    return stages


def _appl_fins(
    p: Painter, f: Frame, face: Face, spots: Sequence[float], z0: float, z1: float, out: float = 0.3
) -> None:
    """Upright fins of render standing `out` from a wall at each of `spots` along it, from `z0`
    to `z1`, lit on their faces and shaded on their sides."""
    for s in spots:
        u0, u1, v0, v1 = face.jut(s - 0.14, s + 0.14, out)
        _hall(p, f, (u0, u1, v0, v1), z0, z1, APPL_RENDER, shade(APPL_COPING, 1.06))


def _appl_tall_window(p: Painter, face: Face, s0: float, s1: float, z0: float, z1: float) -> None:
    """A tall strip of steel window up a stair or tower, glazed in small panes."""
    _pane(p, face, s0 - 0.06, s1 + 0.06, z0 - 0.06, z1 + 0.06, APPL_FRAME)
    _pane(p, face, s0, s1, z0, z1, APPL_GLASS)
    z = z0 + 0.5
    while z < z1:
        _rod(p, face, (s0, z), (s1, z), 0.045, APPL_FRAME)
        z += 0.5
    mid = (s0 + s1) / 2
    _rod(p, face, (mid, z0), (mid, z1), 0.05, APPL_FRAME)
    _pane(p, face, s0 + 0.05, mid - 0.05, z1 - (z1 - z0) * 0.3, z1 - 0.05, shade(APPL_GLASS, 1.3))


def _appl_entrance(p: Painter, f: Frame, face: Face, s0: float, s1: float, high: float) -> None:
    """The entrance in the middle of a front: glazed double doors in chrome frames `high` tall in
    a tall surround of jade faience, over them a lunette of cream faience with a fan of red and
    jade rays and a red keystone, and two steps of terrazzo before them."""
    mid = (s0 + s1) / 2
    crown = high + 1.2 + 0.25 * (s1 - s0)
    _pane(p, face, s0 - 0.4, s1 + 0.4, 0.0, crown + 0.35, APPL_JADE)
    _pane(p, face, s0 - 0.16, s1 + 0.16, 0.0, crown + 0.12, APPL_JADE_DARK)
    _pane(p, face, s0, s1, high + 0.12, crown, (236, 222, 186))
    rays = 9
    for k in range(rays):
        t = math.pi * (k + 0.5) / rays
        reach = min((s1 - s0) / 2 / max(abs(math.cos(t)), 1e-3), (crown - high - 0.2) / math.sin(t))
        end = (mid + reach * math.cos(t), high + 0.18 + reach * math.sin(t))
        _rod(p, face, (mid, high + 0.18), end, 0.12, APPL_RED if k % 2 else APPL_JADE)
    _pane(p, face, mid - 0.25, mid + 0.25, high + 0.12, high + 0.4, APPL_RED)
    _pane(p, face, mid - 0.2, mid + 0.2, crown + 0.12, crown + 0.5, APPL_RED)
    _pane(p, face, s0, s1, 0.0, high, (40, 46, 52))
    for s in (s0 + 0.04, s0 + (s1 - s0) * 0.25, mid, s0 + (s1 - s0) * 0.75, s1 - 0.04):
        _rod(p, face, (s, 0.05), (s, high), 0.06, APPL_CHROME)
    _rod(p, face, (s0, high * 0.72), (s1, high * 0.72), 0.05, APPL_CHROME)
    _rod(p, face, (s0, high - 0.03), (s1, high - 0.03), 0.07, APPL_CHROME)
    _pane(p, face, s0 + 0.08, mid - 0.08, high * 0.75, high - 0.08, shade(APPL_GLASS, 1.4))
    if face.lit:
        terrazzo = (206, 200, 188)
        _hall(
            p,
            face.frame,
            face.jut(s0 - 0.6, s1 + 0.6, 1.2),
            0.0,
            0.16,
            terrazzo,
            shade(terrazzo, 1.05),
        )
        _hall(
            p,
            face.frame,
            face.jut(s0 - 0.3, s1 + 0.3, 0.6),
            0.16,
            0.32,
            terrazzo,
            shade(terrazzo, 1.08),
        )


def _appl_canopy(
    p: Painter,
    f: Frame,
    face: Face,
    s0: float,
    s1: float,
    z: float,
    out: float,
    square_start: bool = False,
) -> None:
    """A thin slab of concrete cantilevered `out` from a wall over a door from `s0` to `s1`, its
    front corners rounded, or its start left square where it meets another wall, a jade line
    along its edge."""
    u0, u1, v0, v1 = face.jut(s0, s1, out)
    r = out * 0.55
    radii = (0.0 if square_start else r, r, 0.0, 0.0) if face.lit else (0.0, r, r, 0.0)
    ground = (u0, u1, v0, v1)
    rnd = _appl_outline(ground, radii)
    _round_band(p, f, rnd, z, z + 0.22, APPL_RENDER)
    _round_band(p, f, rnd, z + 0.06, z + 0.12, APPL_JADE, 0.01)
    p.polygon(
        [f.at(u, v, z + 0.22) for u, v in _appl_plan(ground, radii)], shade(APPL_COPING, 1.06)
    )


def _appl_flagpole(p: Painter, f: Frame, u: float, v: float, z: float, tall: float) -> None:
    """A slim white flagpole with a small pennant of jade and white lifting in the breeze."""
    _rod3(p, f, (u, v, z), (u, v, z + tall), 0.08, (230, 230, 226))
    top = z + tall - 0.1
    pennant = [f.at(u, v, top), f.at(u + 1.2, v - 0.3, top - 0.25), f.at(u, v, top - 0.7)]
    p.polygon(pennant, APPL_JADE)
    p.polygon(
        [f.at(u, v, top - 0.22), f.at(u + 0.7, v - 0.18, top - 0.36), f.at(u, v, top - 0.48)],
        (238, 238, 232),
    )


def _appl_dock(
    p: Painter, f: Frame, u0: float, u1: float, v0: float, v1: float, high: float = 1.1
) -> None:
    """A loading dock of concrete along a wall from `u0` to `u1`, standing out from `v1` to `v0`,
    `high` tall, a black rubber buffer along its edge and steps up at its right end."""
    _block(
        p,
        f,
        _straight(0, 0),
        (u0, u1),
        (-v1, -v0),
        (0, high),
        (178, 176, 168),
        (196, 194, 186),
        0.75,
    )
    for u in np.arange(u0 + 0.8, u1 - 0.4, 2.2):
        _block(
            p,
            f,
            _straight(0, 0),
            (u, u + 0.35),
            (-v0, -v0 + 0.12),
            (high - 0.45, high - 0.08),
            (40, 40, 42),
            (40, 40, 42),
            None,
        )
    for k in reversed(range(4)):
        h = high * (k + 1) / 5
        _block(
            p,
            f,
            _straight(0, 0),
            (u1, u1 + 1.2 - k * 0.3),
            (-v1 + 0.2, -v1 + 1.3),
            (0, h),
            (178, 176, 168),
            (196, 194, 186),
            0.8,
        )


def _appl_load(p: Painter, f: Frame, goods: str) -> Callable[[Local], None]:
    """What a lorry carries on its bed, in local metres: `goods` read from the tail forward, F a
    crated fridge, f a bare fridge, W a crated washing machine, w a bare one, c a cooker, two rows
    side by side, rows parted by /."""

    def load(at: Local) -> None:
        rows = goods.split("/")
        for r, row in enumerate(rows):
            s = 0.5 if r == 0 else -0.5
            if len(rows) == 1:
                s = 0.0
            for k, item in enumerate(row):
                a = 0.2 + k * 0.82
                if item == "F":
                    _appl_fridge(p, f, at, a, s, 1.0, crated=True)
                elif item == "f":
                    _appl_fridge(p, f, at, a, s, 1.0)
                elif item == "W":
                    _appl_washer(p, f, at, a, s, 1.0, crated=True)
                elif item == "w":
                    _appl_washer(p, f, at, a, s, 1.0)
                elif item == "c":
                    _appl_cooker(p, f, at, a, s, 1.0)

    return load


def _appl_goods_row(
    p: Painter, f: Frame, at: Local, items: str, z: float = 0.0, gap: float = 0.08
) -> None:
    """White goods stood in a row along local `a` at `z`: F crated fridge, f fridge, W crated
    washer, w washer, c cooker, a space for a gap."""
    a = 0.0
    for item in items:
        if item == "F":
            _appl_fridge(p, f, at, a, 0.0, z, crated=True)
            a += 0.78
        elif item == "f":
            _appl_fridge(p, f, at, a, 0.0, z)
            a += 0.7
        elif item == "W":
            _appl_washer(p, f, at, a, 0.0, z, crated=True)
            a += 0.7
        elif item == "w":
            _appl_washer(p, f, at, a, 0.0, z)
            a += 0.62
        elif item == "c":
            _appl_cooker(p, f, at, a, 0.0, z)
            a += 0.55
        else:
            a += 0.4
        a += gap


def _appl_lift_room(p: Painter, f: Frame, ground: ApplGround, z0: float, z1: float) -> None:
    """A lift motor room of render on a flat roof, its front corner rounded, a jade line under its
    coping and a louvred vent in its side."""
    u0, u1, v0, v1 = ground
    radii = (0.0, min(1.0, (u1 - u0) / 2), 0.0, 0.0)
    _appl_flat_roof(p, f, ground, radii, z1, parapet=0.2)
    rnd = _appl_block(p, f, ground, z0, z1, radii, plinth=0)
    _round_band(p, f, rnd, z1 - 0.42, z1 - 0.3, APPL_JADE, 0.02)
    side = Face(f, u1, v0, False)
    for k in range(4):
        z = z0 + 0.5 + k * 0.22
        _pane(p, side, (v1 - v0) * 0.35, (v1 - v0) * 0.75, z, z + 0.12, shade(APPL_PLINTH, 1.4))


def _appl_heading(u: float, v: float, turn: float, z: float = 0.0) -> Local:
    """Local metres of a lorry at (u, v, z) heading `turn` degrees round from u towards -v: `a`
    forward, `s` out to its side facing the viewer, `h` up."""
    t = math.radians(turn)
    c, n = math.cos(t), math.sin(t)
    return lambda a, s, h: (u + a * c + s * n, v - a * n - s * c, z + h)


def _appl_gabled_shop(
    p: Painter,
    f: Frame,
    u: tuple[float, float],
    v: tuple[float, float],
    wall_z: float,
    rise: float,
) -> tuple[Face, Face]:
    """A tall press shop from `u[0]` to `u[1]` and `v[0]` back to `v[1]`, its ridge running back
    along v so its lit wall is a gable, under a shallow roof of grey sheeting with a glazed monitor
    along its ridge. Returns its lit gable and its shaded wall."""
    u0, u1 = u
    v0, v1 = v
    um = (u0 + u1) / 2
    top = wall_z + rise
    _hall(p, f, (u0, u1, v0, v1), 0, wall_z, APPL_HALL)
    _face(p, f, [(u0, v0, wall_z), (u0, v1, wall_z), (um, v1, top), (um, v0, top)], APPL_SHEET)
    _face(p, f, [(um, v0, top), (um, v1, top), (u1, v1, wall_z), (u1, v0, wall_z)], APPL_SHEET)
    vv = v0 + 0.6
    while vv < v1 - 0.3:
        _rod3(
            p,
            f,
            (um + 0.05, vv, top - 0.02),
            (u1 - 0.05, vv, wall_z + 0.02),
            0.04,
            shade(APPL_SHEET, 0.84),
        )
        vv += 0.9
    mw, mh = (u1 - u0) * 0.14, 1.2
    zm = top - rise * mw / (um - u0)
    mv0, mv1 = v0 + 1.2, v1 - 1.2
    _face(
        p,
        f,
        [(um + mw, mv0, zm), (um + mw, mv1, zm), (um + mw, mv1, zm + mh), (um + mw, mv0, zm + mh)],
        APPL_NORTH_LIGHT,
    )
    vv = mv0
    while vv <= mv1 + 1e-6:
        _rod3(p, f, (um + mw + 0.02, vv, zm), (um + mw + 0.02, vv, zm + mh), 0.06, (70, 76, 80))
        vv += 1.1
    _face(
        p,
        f,
        [(um - mw, mv0, zm), (um + mw, mv0, zm), (um + mw, mv0, zm + mh), (um - mw, mv0, zm + mh)],
        APPL_HALL,
    )
    _face(
        p,
        f,
        [
            (um - mw - 0.25, mv0 - 0.2, zm + mh),
            (um + mw + 0.25, mv0 - 0.2, zm + mh),
            (um + mw + 0.25, mv1 + 0.2, zm + mh),
            (um - mw - 0.25, mv1 + 0.2, zm + mh),
        ],
        shade(APPL_SHEET, 1.02),
    )
    _face(
        p,
        f,
        [(u0, v0, 0), (u1, v0, 0), (u1, v0, wall_z), (um, v0, top), (u0, v0, wall_z)],
        APPL_HALL,
    )
    lit = Face(f, u0, v0, True)
    _rod3(p, f, (u0 - 0.05, v0 - 0.08, wall_z), (um, v0 - 0.08, top + 0.05), 0.18, APPL_COPING)
    _rod3(
        p,
        f,
        (um, v0 - 0.08, top + 0.05),
        (u1 + 0.05, v0 - 0.08, wall_z),
        0.18,
        shade(APPL_COPING, 0.92),
    )
    return lit, Face(f, u1, v0, False)


# The small works.


def appliance_factory() -> Sprite:
    """A modest appliance works of the streamline style: a two-storey front of white render 15 by
    7.5 m on a black plinth, its front corner rounded with two bands of steel windows running
    round it and three jade speed lines under its coping, a stepped entrance bay in jade and red
    faience rising over it; behind, one assembly hall under three sawtooth north lights; at its
    side a dock under a rounded canopy where a maroon lorry stands loading crated refrigerators
    and washing machines, a man wheeling one more on a sack truck, coils of sheet steel by the
    hall's end and geraniums along the front."""
    rng = random.Random(1936)
    p, f = _appl_frame(46, 42, (23, 28), (11.5, 8.5))
    lay_ground(
        p,
        f,
        [(14.4, -1.6), (20.6, -2.2), (24.2, -0.4), (24.6, 7.6), (14.4, 7.6)],
        "concrete",
        kerb=True,
        seed=4,
    )
    lay_ground(
        p, f, [(21.0, 8.4), (24.8, 8.4), (24.8, 13.6), (21.0, 13.6)], "concrete", kerb=True, seed=6
    )
    lay_ground(
        p, f, [(4.0, -2.6), (7.6, -2.6), (7.6, -0.9), (4.0, -0.9)], "concrete", kerb=True, seed=7
    )
    _appl_cast(p, f, (1.0, 21.0, 7.5, 19.0), 7)
    _appl_sawtooth(p, f, (1.0, 21.0), (7.5, 19.0), 3, 5.0, 2.1, seed=2)
    hall_side = Face(f, 21.0, 7.5, False)
    _appl_band(p, hall_side, 5.2, 10.8, 3.0, 4.3)
    _appl_roller_door(p, hall_side, 1.6, 4.2, 0.0, 3.5, open_to=2.9)
    hall_lit = Face(f, 1.0, 7.5, True)
    for s0 in (14.4, 17.4):
        _appl_roller_door(p, hall_lit, s0, s0 + 2.4, 0.0, 3.3, open_to=2.8 if s0 < 16 else None)
    _appl_band(p, hall_lit, 14.2, 19.6, 3.9, 4.6)

    ground = (0.0, 15.0, 0.0, 7.5)
    radii = (0.0, 2.6, 0.0, 0.0)
    _appl_flat_roof(p, f, ground, radii, 7.6, seed=3)
    _appl_lift_room(p, f, (9.4, 11.8, 4.0, 6.2), 7.05, 8.7)
    rnd = _appl_block(p, f, ground, 0.0, 7.6, radii)
    _appl_streaks(p, f, rnd, 0.6, 7.4, 11)
    length = rnd.length
    for z0, z1 in ((1.3, 2.75), (4.3, 5.75)):
        _appl_ribbon(p, f, rnd, 8.5, length - 1.4, z0, z1)
        _appl_ribbon(p, f, rnd, 0.6, 3.0, z0, z1)
    _appl_speed_lines(p, f, rnd, 8.2, length - 0.2, 7.6)

    bay = (3.4, 8.0, -1.0, 0.8)
    stages = _appl_steps_up(p, f, bay, 0.0, 9.6, ((0.5, 0.9), (0.55, 0.8)))
    lit = stages[0][0]
    _appl_entrance(p, f, lit, 1.6, 3.0, 2.3)
    _appl_tall_window(p, lit, 1.6, 3.0, 4.7, 8.2)
    _appl_fins(p, f, lit, (0.55, 1.0, 3.6, 4.05), 4.4, 9.0, 0.2)
    top = stages[-1]
    _appl_flagpole(p, f, (top[2][0] + top[2][1]) / 2, (top[2][2] + top[2][3]) / 2, top[4], 3.2)

    _appl_flower_bed(p, f, 0.4, 3.2, -1.0, -0.1, rng)
    _appl_flower_bed(p, f, 8.2, 12.2, -1.0, -0.1, rng)

    _appl_dock(p, f, 15.0, 20.6, 6.0, 7.5)
    _appl_canopy(p, f, hall_lit, 14.0, 19.8, 4.0, 1.9, square_start=True)
    _appl_goods_row(p, f, _straight(15.8, 6.9, 1.1), "Ff W")
    _appl_goods_row(p, f, _straight(19.0, 6.9, 1.1), "Fw")
    _appl_person(p, f, 18.4, 6.5, APPL_BROWN_COAT, z=1.1, arms="lift")
    _appl_coil(p, f, 22.2, 10.4)
    _appl_coil(p, f, 22.6, 12.6)
    _appl_sheets(p, f, 21.5, 9.0, 6)

    _appl_lorry(p, f, _straight(15.4, 4.6), APPL_LORRIES[0], _appl_load(p, f, "fFwW/Ffcf"))
    _appl_sack_truck(p, f, 15.6, 0.9, APPL_OVERALLS, washer=False)
    _appl_goods_row(p, f, _straight(20.2, 0.6), "fW")
    _appl_person(p, f, 22.8, 1.2, APPL_WHITE_COAT, cap=None)
    return p.sprite()


# The big works.


def big_appliance_factory() -> Sprite:
    """An appliance works of the streamline style: a three-storey front of white render 30 by
    8.5 m, rounded at both ends with three bands of steel windows running round them under jade
    speed lines, and at its middle a stepped entrance tower of fins and a tall stair window rising
    to 19 m, its doors in jade faience under a fan of jade and red rays and a rounded canopy;
    behind, a great assembly hall under four sawtooth north lights; at its side a tall gabled press
    shop with a glazed monitor, a yellow gantry over its yard of steel coils and a lorry bringing
    one more; and at the dock under a rounded canopy a green lorry loading refrigerators, washing
    machines and cookers, men wheeling them out on sack trucks, and geraniums and limes along the
    front."""
    rng = random.Random(1938)
    p, f = _appl_frame(64, 56, (32, 36), (21.5, 11.0))
    lay_ground(
        p,
        f,
        [(29.6, -1.0), (36.4, -2.8), (45.6, -2.8), (46.8, 2.0), (46.6, 10.2), (29.6, 10.2)],
        "concrete",
        kerb=True,
        seed=21,
    )
    lay_ground(
        p,
        f,
        [(11.4, -4.8), (18.6, -4.8), (18.6, -1.4), (11.4, -1.4)],
        "concrete",
        kerb=True,
        seed=22,
    )
    _appl_cast(p, f, (39.0, 46.0, 10.0, 23.0), 11)
    _appl_sawtooth(p, f, (1.0, 39.0), (8.5, 26.0), 4, 5.6, 2.3, seed=12)
    hall_lit = Face(f, 1.0, 8.5, True)
    for s0 in (30.0, 33.4):
        _appl_roller_door(p, hall_lit, s0, s0 + 2.6, 0.0, 3.4, open_to=2.9 if s0 < 32 else None)
    _appl_band(p, hall_lit, 29.4, 37.6, 4.2, 5.0)
    press, press_side = _appl_gabled_shop(p, f, (39.0, 46.0), (10.0, 23.0), 8.4, 2.3)
    _appl_band(p, press_side, 1.0, 12.0, 5.6, 7.0)
    _appl_roller_door(p, press, 1.6, 5.4, 0.0, 4.6, open_to=3.9)
    _appl_band(p, press, 0.8, 6.2, 6.0, 7.4)
    for cu, cv in ((44.6, 8.6), (44.8, 6.6), (44.8, 4.6)):
        _appl_coil(p, f, cu, cv, 0.64)
    _appl_sheets(p, f, 38.0, 3.0, 7)

    ground = (0.0, 30.0, 0.0, 8.5)
    radii = (3.0, 3.0, 0.0, 0.0)
    _appl_flat_roof(p, f, ground, radii, 11.0, seed=13)
    _appl_lift_room(p, f, (22.0, 25.0, 4.5, 7.0), 10.45, 12.2)
    for u in (6.0, 9.0):
        _hall(p, f, (u, u + 0.7, 5.0, 5.7), 10.45, 11.4, (150, 150, 146), (170, 170, 166))
    rnd = _appl_block(p, f, ground, 0.0, 11.0, radii)
    _appl_streaks(p, f, rnd, 0.6, 10.8, 14)
    length = rnd.length
    for z0 in (1.3, 4.8, 8.3):
        _appl_ribbon(p, f, rnd, 0.2, length - 1.6, z0, z0 + 1.5)
    _appl_speed_lines(p, f, rnd, 0.2, length - 0.4, 11.0)

    _appl_flower_bed(p, f, 1.2, 11.0, -1.2, -0.2, rng)
    _appl_flower_bed(p, f, 19.0, 27.6, -1.2, -0.2, rng)
    tower = (12.0, 18.0, -1.6, 2.2)
    stages = _appl_steps_up(p, f, tower, 0.0, 15.4, ((0.55, 1.2), (0.55, 1.0), (0.5, 0.9)))
    lit, side = stages[0][0], stages[0][1]
    _appl_entrance(p, f, lit, 1.9, 4.1, 2.5)
    _appl_tall_window(p, lit, 2.25, 3.75, 5.3, 14.0)
    _appl_fins(p, f, lit, (0.75, 1.5, 4.5, 5.25), 5.0, 14.8, 0.25)
    _appl_tall_window(p, side, 1.4, 2.4, 4.0, 13.6)
    _pane(p, lit, 0.3, 5.7, 14.3, 14.7, APPL_RED)
    top = stages[-1]
    _appl_flagpole(p, f, (top[2][0] + top[2][1]) / 2, (top[2][2] + top[2][3]) / 2, top[4], 3.6)
    for u in (9.4, 21.0):
        _appl_tree(p, f, u, -3.0, 5.2, rng)

    _appl_dock(p, f, 30.0, 38.2, 7.0, 8.5)
    _appl_canopy(p, f, hall_lit, 29.0, 37.2, 4.2, 2.0, square_start=True)
    _appl_goods_row(p, f, _straight(30.6, 7.9, 1.1), "Ffw c F")
    _appl_goods_row(p, f, _straight(35.6, 7.9, 1.1), "WwF")
    _appl_person(p, f, 34.6, 7.4, APPL_BROWN_COAT, z=1.1, arms="lift")
    _appl_lorry(p, f, _straight(30.4, 5.5), APPL_LORRIES[1], _appl_load(p, f, "fFwwc/Fffw"))
    _appl_lorry(
        p,
        f,
        _appl_heading(42.0, 10.0, 90),
        APPL_LORRIES[2],
        lambda at: _appl_coil(p, f, *at(2.4, 0.0, 0.0)[:2], 0.62, z=1.0),
    )
    _appl_sack_truck(p, f, 31.0, 1.6, APPL_OVERALLS, washer=False)
    _appl_sack_truck(p, f, 34.6, 0.6, APPL_BROWN_COAT)
    _appl_person(p, f, 38.0, 0.4, APPL_WHITE_COAT, cap=None)
    _appl_person(p, f, 14.6, -3.2, (52, 56, 66), cap=(40, 40, 44))
    return p.sprite()


# The mega works.


def _appl_pavilion(
    p: Painter,
    f: Frame,
    ground: ApplGround,
    high: float,
    radii: tuple[float, float, float, float],
    bow: tuple[float, float],
    seed: int,
) -> Round:
    """An end pavilion of the grand front: a stair tower of render on `ground` `high` tall, a
    corner rounded, glazed from top to bottom round its curve from `bow[0]` to `bow[1]` along its
    seen outline, under jade speed lines and a flat roof."""
    _appl_flat_roof(p, f, ground, radii, high, seed=seed)
    rnd = _appl_block(p, f, ground, 0.0, high, radii)
    _appl_streaks(p, f, rnd, 0.6, high - 0.2, seed)
    a0, a1 = bow
    _round_band(p, f, rnd, 1.1, high - 1.6, APPL_FRAME, 0.01, a0 - 0.08, a1 + 0.08)
    _round_band(p, f, rnd, 1.2, high - 1.7, APPL_GLASS, 0.02, a0, a1)
    count = max(2, round((a1 - a0) / 0.8))
    for k in range(count + 1):
        u, v, tone = rnd.at(a0 + (a1 - a0) * k / count, 0.03)
        _bar(p, f.at(u, v, 1.2), f.at(u, v, high - 1.7), 0.06 * M, shade(APPL_FRAME, tone))
    z = 1.8
    while z < high - 1.8:
        _round_band(p, f, rnd, z, z + 0.05, APPL_FRAME, 0.03, a0, a1)
        z += 0.6
    _round_band(p, f, rnd, high - 4.5, high - 1.7, shade(APPL_GLASS, 1.3), 0.025, a0, (a0 + a1) / 2)
    _appl_speed_lines(p, f, rnd, 0.0, rnd.length, high)
    return rnd


def _appl_chimney(p: Painter, f: Frame, u: float, v: float, tall: float, r: float) -> None:
    """The boiler house's chimney: a slender tapering shaft of white render ringed in jade near
    its top under a dark cap, a wisp of pale smoke leaving it."""
    _cylinder(p, f, (u, v, 0.0), (u, v, tall), r, APPL_RENDER, r1=r * 0.72, cap=APPL_DARK, steps=18)
    for k in range(3):
        z = tall - 1.2 - k * 0.7
        rr = r * (1 - 0.28 * z / tall) + 0.04
        _cylinder(p, f, (u, v, z), (u, v, z + 0.3), rr, APPL_JADE, steps=18)
    rr = r * 0.72 + 0.1
    _cylinder(
        p, f, (u, v, tall - 0.3), (u, v, tall + 0.05), rr, APPL_DARK, cap=(30, 28, 30), steps=18
    )
    x, y = f.at(u, v, tall)
    blobs = [
        (x + (dx - q) * M, y + (dy - q) * M, x + (dx + q) * M, y + (dy + q) * M)
        for dx, dy, q in ((0.3, -0.8, 0.6), (1.2, -1.8, 0.85), (2.4, -2.6, 1.0))
    ]
    p.soft(blobs, APPL_SMOKE, 0.55, 0.35)


def _appl_warehouse(p: Painter, f: Frame, ground: ApplGround, high: float) -> Face:
    """The dispatch warehouse: a block of white render on `ground`, its front corner rounded, a
    band of steel windows high round it under jade speed lines, four roller doors along its lit
    wall. Returns its lit wall."""
    u0, _, v0, _ = ground
    radii = (0.0, 2.4, 0.0, 0.0)
    _appl_flat_roof(p, f, ground, radii, high, seed=41)
    rnd = _appl_block(p, f, ground, 0.0, high, radii)
    _appl_streaks(p, f, rnd, 0.6, high - 0.2, 41)
    _appl_ribbon(p, f, rnd, 0.6, rnd.length - 1.0, high - 3.0, high - 1.6, 1.1)
    _appl_speed_lines(p, f, rnd, 0.3, rnd.length - 0.3, high)
    lit = Face(f, u0, v0, True)
    for k, s0 in enumerate((0.8, 3.7, 6.6, 9.5)):
        _appl_roller_door(p, lit, s0, s0 + 2.3, 0.0, 3.6, open_to=3.0 if k != 2 else None)
    return lit


# How far a whole-cell works' foot may reach from the middle of its cell towards each edge, in
# painter units: the game's foot line (scenery.FOOT_REACH, 0.8) of a cell 32 pixels across.
APPL_FOOT_HALF = 16 * 0.8 / SCALE
APPL_FOOT_TOP = 32 / math.sqrt(3) * 0.5 * 0.8 / SCALE


def _appl_hex(inset: float = 0.0) -> list[tuple[float, float]]:
    """The corners of the hexagon a whole-cell works' foot must stay inside, on the ground in
    metres (u, v) round the middle of the cell, `inset` metres in from its edges: back, right top,
    right bottom, front, left bottom and left top."""
    half, top = APPL_FOOT_HALF - inset * M * 1.15, APPL_FOOT_TOP - inset * M * 0.66
    corners = [
        (0, -top),
        (half, -top / 2),
        (half, top / 2),
        (0, top),
        (-half, top / 2),
        (-half, -top / 2),
    ]
    return [((x / M + 2 * y / M) / 2, (x / M - 2 * y / M) / 2) for x, y in corners]


def _appl_within(
    outline: list[tuple[float, float]], inset: float = 2.0
) -> list[tuple[float, float]]:
    """The part of `outline` (u, v) inside the foot line of the cell set `inset` metres in."""
    return _clip(outline, _appl_hex(inset))


def _appl_fountain(p: Painter, f: Frame, u: float, v: float, r: float) -> None:
    """A round pool in the forecourt, its low wall faced in jade faience under a coping of render,
    a stepped basin in its middle and a jet of water rising and falling back."""
    _cylinder(p, f, (u, v, 0.0), (u, v, 0.45), r, APPL_JADE, cap=APPL_COPING, steps=28)
    _cylinder(p, f, (u, v, 0.45), (u, v, 0.55), r + 0.08, APPL_COPING, cap=APPL_COPING, steps=28)
    water = [
        f.at(u + (r - 0.3) * math.cos(t), v + (r - 0.3) * math.sin(t), 0.5)
        for t in np.linspace(0, 2 * math.pi, 29)[:-1]
    ]
    p.polygon(water, (92, 124, 140))
    sheen = [
        f.at(u - 0.4 + (r - 1.0) * 0.6 * math.cos(t), v + 0.3 + (r - 1.0) * 0.35 * math.sin(t), 0.5)
        for t in np.linspace(0, 2 * math.pi, 17)[:-1]
    ]
    p.polygon(sheen, (128, 160, 176))
    _cylinder(p, f, (u, v, 0.5), (u, v, 1.0), 0.7, APPL_RENDER, cap=APPL_COPING, steps=16)
    _cylinder(p, f, (u, v, 1.0), (u, v, 1.4), 0.35, APPL_RENDER, cap=(92, 124, 140), steps=12)
    x, y = f.at(u, v, 1.4)
    p.soft([(x - 0.12 * M, y - 2.4 * M, x + 0.12 * M, y)], (236, 242, 246), 0.85, 0.08)
    p.soft(
        [
            (x - 0.9 * M, y - 2.2 * M, x - 0.2 * M, y - 0.4 * M),
            (x + 0.2 * M, y - 2.2 * M, x + 0.9 * M, y - 0.4 * M),
        ],
        (230, 238, 244),
        0.45,
        0.15,
    )


def _appl_water_tower(p: Painter, f: Frame, u: float, v: float, tall: float) -> None:
    """The works' water tower in the streamline style: a round tank of white render banded with
    jade speed lines under a shallow cone, on a slender shaft with four fins running up it."""
    tank = tall - 4.6
    for du, dv in ((1.0, 0.0), (0.0, -1.0), (-1.0, 0.0), (0.0, 1.0)):
        _block(
            p,
            f,
            _straight(u + du * 1.3, v + dv * 1.3),
            (-0.2, 0.2),
            (-0.2, 0.2),
            (0.0, tank),
            APPL_RENDER,
            APPL_COPING,
            0.8,
        )
    _cylinder(p, f, (u, v, 0.0), (u, v, tank), 1.3, APPL_RENDER, r1=1.0, steps=18)
    _cylinder(
        p, f, (u, v, tank - 0.3), (u, v, tank), 2.6, APPL_COPING, r1=3.1, cap=APPL_COPING, steps=24
    )
    _cylinder(p, f, (u, v, tank), (u, v, tall - 0.6), 3.1, APPL_RENDER, steps=24)
    for k in range(3):
        z = tall - 1.3 - 0.45 * k
        _cylinder(p, f, (u, v, z), (u, v, z + 0.16), 3.13, APPL_JADE, steps=24)
    _cylinder(p, f, (u, v, tall - 0.6), (u, v, tall + 0.4), 3.2, APPL_COPING, r1=0.5, steps=24)
    _rod3(p, f, (u, v, tall + 0.4), (u, v, tall + 1.6), 0.08, (90, 92, 96))


def _appl_forklift(p: Painter, f: Frame, at: Local, paint: RGB, load: str = "F") -> None:
    """A small forklift truck of the 1950s in local metres `at`, its forks at the far end of `a`:
    a squat body with a counterweight, a driver on its seat, its mast and forks carrying a white
    good."""
    for a in (0.3, 1.3):
        for s in (-0.5, 0.5):
            _cylinder(p, f, at(a, s - 0.1, 0.25), at(a, s + 0.1, 0.25), 0.25, APPL_TYRE, steps=10)
    _block(p, f, at, (0.0, 1.6), (-0.55, 0.55), (0.2, 0.95), paint, shade(paint, 1.1), 0.75)
    _block(
        p,
        f,
        at,
        (-0.15, 0.35),
        (-0.55, 0.55),
        (0.2, 1.15),
        shade(paint, 0.8),
        shade(paint, 0.95),
        0.75,
    )
    x, y = f.at(*at(0.7, 0.0, 1.0))
    k = M
    p.polygon(
        [
            (x - 0.22 * k, y),
            (x + 0.22 * k, y),
            (x + 0.2 * k, y - 0.62 * k),
            (x - 0.2 * k, y - 0.62 * k),
        ],
        APPL_OVERALLS,
    )
    p.blob(x - 0.13 * k, y - 0.92 * k, x + 0.13 * k, y - 0.62 * k, APPL_SKIN)
    p.blob(x - 0.15 * k, y - 0.98 * k, x + 0.15 * k, y - 0.82 * k, (60, 58, 56))
    for s in (-0.4, 0.4):
        _rod3(p, f, at(1.7, s, 0.1), at(1.7, s, 2.3), 0.09, (60, 62, 66))
    _rod3(p, f, at(1.7, -0.4, 2.25), at(1.7, 0.4, 2.25), 0.07, (60, 62, 66))
    for s in (-0.25, 0.25):
        _rod3(p, f, at(1.75, s, 0.32), at(2.6, s, 0.32), 0.08, (80, 82, 86))
    if load == "F":
        _appl_fridge(p, f, at, 1.85, 0.0, 0.36, crated=True)
    else:
        _appl_washer(p, f, at, 1.9, 0.0, 0.36)


def _appl_rooflight(p: Painter, f: Frame, u: float, v: float, z: float) -> None:
    """A low glazed rooflight on a flat roof, 2.4 by 1.6 m, its glass ridged."""
    _block(
        p, f, _straight(u, v), (0.0, 2.4), (-0.8, 0.8), (z, z + 0.35), APPL_COPING, APPL_COPING, 0.8
    )
    _appl_flat(
        p,
        f,
        [
            (u + 0.1, v - 0.7, z + 0.35),
            (u + 2.3, v - 0.7, z + 0.35),
            (u + 2.3, v, z + 0.75),
            (u + 0.1, v, z + 0.75),
        ],
        APPL_NORTH_LIGHT,
    )
    _appl_flat(
        p,
        f,
        [
            (u + 0.1, v, z + 0.75),
            (u + 2.3, v, z + 0.75),
            (u + 2.3, v + 0.7, z + 0.35),
            (u + 0.1, v + 0.7, z + 0.35),
        ],
        shade(APPL_NORTH_LIGHT, 0.8),
    )
    _appl_flat(
        p,
        f,
        [(u + 2.3, v - 0.7, z + 0.35), (u + 2.3, v + 0.7, z + 0.35), (u + 2.3, v, z + 0.75)],
        shade(APPL_COPING, 0.8),
    )


def mega_appliance_factory() -> Sprite:
    """A great appliance works of the streamline style filling its whole cell, the landmark of
    its trade: a grand front of white render 38 m long, three bands of steel windows running
    between two end pavilions whose rounded corners are glazed from top to bottom, and at its
    middle a stepped tower of fins and faience rising to 27 m with a flag on it, its doors in
    jade under a fan of jade and red rays; before it a forecourt with a round pool and fountain
    faced in jade, flower beds, clipped hedges and limes; behind, a field of assembly halls under
    five sawtooth north lights, a tall press shop with a glazed monitor, a water tower banded in
    jade and a boiler house with a slender white chimney; and at the side a dispatch warehouse
    with a long dock under a rounded canopy, its yard full of lorries loading refrigerators,
    washing machines and cookers, a forklift carrying a crated one and goods stacked waiting."""
    rng = random.Random(1932)
    p, f = _appl_frame(72, 84, (36, 54), (0.0, 0.0))
    lay_ground(
        p,
        f,
        _appl_within(
            [(12.6, -6.4), (17.0, -6.4), (17.0, -9.0), (34.0, -9.0), (34.0, -30.0), (12.6, -30.0)],
            1.0,
        ),
        "concrete",
        kerb=True,
        seed=31,
    )
    lay_ground(
        p,
        f,
        _appl_within(
            [
                (-7.0, -18.6),
                (3.0, -18.6),
                (5.8, -21.4),
                (5.8, -27.6),
                (3.0, -30.4),
                (-7.0, -30.4),
                (-9.8, -27.6),
                (-9.8, -21.4),
            ],
            1.0,
        ),
        "concrete",
        kerb=True,
        seed=32,
    )
    lay_ground(
        p,
        f,
        [(12.0, 11.0), (17.0, 11.0), (17.0, 15.6), (12.0, 15.6)],
        "concrete",
        kerb=True,
        seed=38,
    )

    _appl_water_tower(p, f, -21.8, 17.6, 22.0)
    _appl_chimney(p, f, 10.5, 25.0, 33.0, 1.1)
    press, _ = _appl_pitched(p, f, (-19.0, 5.0), (15.0, 23.0), 9.6, 2.6)
    _appl_band(p, press, 1.0, 23.0, 7.0, 8.6, 1.3)
    _hall(p, f, (6.0, 13.0, 16.0, 23.0), 0, 7.2, APPL_HALL, shade(APPL_COPING, 1.0))
    boiler = Face(f, 13.0, 16.0, False)
    _appl_band(p, boiler, 1.0, 6.0, 4.6, 6.0)
    _appl_roller_door(p, Face(f, 6.0, 16.0, True), 3.6, 6.0, 0.0, 3.2)
    _cylinder(
        p, f, (15.0, 13.4, 0.0), (15.0, 13.4, 4.2), 1.6, APPL_RENDER, cap=APPL_COPING, steps=20
    )
    _cylinder(p, f, (15.0, 13.4, 3.4), (15.0, 13.4, 3.6), 1.63, APPL_JADE, steps=20)

    _appl_cast(p, f, (-21.0, 11.0, -6.5, 15.0), 8)
    _appl_sawtooth(p, f, (-21.0, 11.0), (-6.5, 15.0), 5, 5.8, 2.3, seed=33)
    whs = _appl_warehouse(p, f, (11.0, 26.0, -6.5, 11.0), 8.6)
    for ru in (13.4, 17.4, 21.4):
        for rv in (-2.0, 2.5, 7.0):
            _appl_rooflight(p, f, ru, rv, 8.05)

    _appl_pavilion(p, f, (-21.0, -15.0, -16.2, -6.5), 15.6, (2.8, 0.0, 0.0, 0.0), (0.8, 3.6), 37)
    ground = (-15.0, 11.0, -15.0, -6.5)
    _appl_flat_roof(p, f, ground, (0.0, 0.0, 0.0, 0.0), 12.6, seed=34)
    _appl_lift_room(p, f, (5.0, 8.0, -11.0, -8.4), 12.05, 13.8)
    for u in (-12.4, -9.8):
        _hall(p, f, (u, u + 0.7, -10.4, -9.7), 12.05, 13.0, (150, 150, 146), (170, 170, 166))
    rnd = _appl_block(p, f, ground, 0.0, 12.6, (0.0, 0.0, 0.0, 0.0))
    _appl_streaks(p, f, rnd, 0.6, 12.4, 36)
    for z0 in (1.4, 5.1, 8.8):
        _appl_ribbon(p, f, rnd, 0.0, 26.0, z0, z0 + 1.6)
    _appl_speed_lines(p, f, rnd, 0.0, 26.0, 12.6)
    right = _appl_pavilion(
        p, f, (11.0, 17.0, -16.2, -6.5), 15.6, (0.0, 2.8, 0.0, 0.0), (5.4, 9.4), 35
    )
    for z0 in (1.4, 5.1, 8.8):
        _appl_ribbon(p, f, right, 10.2, right.length - 0.4, z0, z0 + 1.6)
    _appl_tall_window(p, Face(f, 11.0, -16.2, True), 1.0, 1.9, 1.6, 13.2)

    tower = (-5.5, 1.5, -18.4, -12.4)
    stages = _appl_steps_up(
        p, f, tower, 0.0, 21.4, ((0.6, 1.5), (0.6, 1.3), (0.55, 1.2), (0.5, 1.0), (0.45, 0.9))
    )
    lit, side = stages[0][0], stages[0][1]
    _pane(p, lit, 0.3, 6.7, 20.1, 20.5, APPL_RED)
    _appl_entrance(p, f, lit, 2.1, 4.9, 2.8)
    for s0 in (1.15, 3.05, 4.95):
        _appl_tall_window(p, lit, s0, s0 + 0.9, 5.8, 19.8)
    _appl_fins(p, f, lit, (0.6, 2.5, 4.5, 6.4), 5.5, 20.9, 0.3)
    _appl_tall_window(p, side, 1.6, 2.8, 4.4, 19.4)
    _appl_tall_window(p, side, 3.6, 4.6, 4.4, 19.4)
    top = stages[-1]
    _appl_flagpole(p, f, (top[2][0] + top[2][1]) / 2, (top[2][2] + top[2][3]) / 2, top[4], 4.6)

    _appl_flower_bed(p, f, -14.4, -6.4, -16.4, -15.3, rng)
    _appl_flower_bed(p, f, 2.4, 10.4, -16.4, -15.3, rng)
    _appl_flower_bed(p, f, -20.4, -16.0, -17.6, -16.6, rng)
    _appl_hedge(p, f, -14.0, -6.8, -18.6, -17.8)
    _appl_hedge(p, f, 2.8, 10.0, -18.6, -17.8)
    for u, v in ((-13.0, -21.0), (-17.4, -20.0), (9.0, -21.0)):
        _appl_tree(p, f, u, v, 5.8, rng)

    _appl_dock(p, f, 17.0, 24.6, -8.0, -6.5)
    _appl_canopy(p, f, whs, 6.0, 14.4, 4.6, 2.3, square_start=True)
    _appl_goods_row(p, f, _straight(17.4, -7.1, 1.1), "Ffw cF")
    _appl_goods_row(p, f, _straight(21.9, -7.1, 1.1), "wFf")
    _appl_person(p, f, 21.8, -7.4, APPL_BROWN_COAT, z=1.1, arms="lift")
    _appl_person(p, f, 24.2, -7.4, APPL_BROWN_COAT, z=1.1)
    _appl_lorry(p, f, _straight(17.4, -9.3), APPL_LORRIES[0], _appl_load(p, f, "fFwWf/fwcFf"))
    for k, v in enumerate((-12.4, -13.6)):
        _appl_goods_row(p, f, _straight(17.6, v), "fwf" if k else "FfW")
    _appl_forklift(p, f, _appl_heading(16.4, -17.2, 25), (204, 140, 52))
    _appl_lorry(
        p, f, _appl_heading(22.6, -11.2, 90), APPL_LORRIES[1], _appl_load(p, f, "wWfF/fFww")
    )
    _appl_lorry(p, f, _straight(12.4, -20.4), APPL_LORRIES[3], _appl_load(p, f, "fFf/wwF"))
    _appl_sack_truck(p, f, 18.8, -17.2, APPL_OVERALLS, washer=False)
    _appl_person(p, f, 20.6, -21.0, APPL_WHITE_COAT, cap=None)
    _appl_person(p, f, 20.0, -15.6, APPL_BROWN_COAT)

    _appl_fountain(p, f, -2.0, -24.8, 2.4)
    for u, v in ((-9.0, -22.8), (5.0, -22.8), (-7.4, -28.6), (2.8, -27.0)):
        _appl_tree(p, f, u, v, 5.6, rng)
    _appl_person(p, f, -0.6, -20.6, (52, 56, 66), cap=(40, 40, 44))
    _appl_person(p, f, -3.4, -21.2, (120, 60, 64), cap=None)
    _appl_person(p, f, -5.6, -26.8, (70, 84, 66), cap=(56, 52, 48))
    return p.sprite()
