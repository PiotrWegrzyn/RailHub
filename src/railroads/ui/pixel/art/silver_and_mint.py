"""The silver mine and the mint, built like models on a layout and measured in metres by the house
(parts.METRE).

The silver mine is a hard-rock mine of the nineteenth century in grey granite under slate-blue
roofs: a Malakow tower over its shaft, square and fortified, with silvered sheaves turning on a
steel frame on its battlements and the winding engine house behind it; a smelting house open
along its front on its reverberatory furnaces glowing, their long stone flue climbing the barren
hillside behind to a tall square stack; round buddles and a tarn of grey slime shining silver, heaps
of blue-grey galena with tubs on rails; and at the front the white mine house, its strongroom door
of iron and a trolley of polished silver bars before it, a bell turret on its roof under a
silvered cupola.

The mint is a grand neoclassical palace of pale limestone in a big town: a rusticated ground
floor barred with iron, tall windows, a columned portico up a flight of steps under a pediment
bearing a great coin of gold in a silver ring, a copper-green dome, and in its yard the coining
press hall with an octagonal stack and an armoured strongbox van at the strongroom door."""

import math
import random
from itertools import pairwise

import numpy as np

from railroads.ui.pixel.art.arms_and_rails import (
    _cylinder,
    _face,
    _seen_through,
    _tone,
    _turned3,
)
from railroads.ui.pixel.art.collieries import _land, _sheave, _speckle, _swell, _tub
from railroads.ui.pixel.art.commerce import _glint
from railroads.ui.pixel.art.gas_works import _gas_disc, _gas_drum, _gas_heap, _gas_lamp
from railroads.ui.pixel.art.homes import (
    Face,
    Frame,
    Slope,
    Wall,
    _caps,
    _hall,
    _ledge,
    _pane,
    _quoins,
    _rod,
    _roof_plane,
    _shadow,
)
from railroads.ui.pixel.art.painter import CHIMNEY_SHARE, RGB, Painter, Point, Sprite, shade
from railroads.ui.pixel.art.parts import METRE, _bar

SILVER_GRANITE: RGB = (160, 162, 166)
SILVER_DRESSED: RGB = (194, 196, 198)
SILVER_PLINTH: RGB = (112, 114, 120)
SILVER_SLATE: RGB = (76, 88, 110)
SILVER_PLASTER: RGB = (238, 236, 230)
SILVER_GLASS: RGB = (48, 58, 74)
SILVER_IRON: RGB = (50, 54, 60)
SILVER_STEEL: RGB = (176, 184, 196)
SILVER_METAL: RGB = (212, 218, 228)
SILVER_SHINE: RGB = (252, 253, 255)
SILVER_GALENA: RGB = (92, 100, 118)
SILVER_SLIME: RGB = (170, 172, 168)
SILVER_TARN: RGB = (148, 166, 180)
SILVER_YARD: RGB = (134, 130, 120)
SILVER_DUST: RGB = (88, 92, 102)
SILVER_BRICK: RGB = (128, 72, 58)
SILVER_BLUE_BRICK: RGB = (70, 74, 90)
SILVER_FIRE: RGB = (252, 146, 54)
SILVER_HEAT: RGB = (255, 224, 144)
SILVER_DARK: RGB = (30, 28, 30)
SILVER_SMOKE: RGB = (206, 204, 188)
SILVER_TIMBER: RGB = (112, 88, 64)
SILVER_FUME_LAND: RGB = (132, 126, 112)
SILVER_HEATH: RGB = (116, 112, 84)
SILVER_GRASS: RGB = (108, 136, 72)

# Where the smelter's stack stands on the crest of the spur behind the works, and how the spur
# rises round it: its crest (u, v), its reach across the view (along u + v) and into it (along
# v - u), and its height, in metres.
SILVER_HILL = (-4.5, 21.5, 6.5, 12.0, 6.5)


def _silver_hill(u: float, v: float) -> float:
    """How high the barren spur behind the silver mine stands over (u, v): a ridge running back
    into the view, its crest flattened where the stack stands, rough with knolls."""
    hu, hv, across, into, high = SILVER_HILL
    a = ((u - hu) + (v - hv)) / math.sqrt(2)
    b = ((v - hv) - (u - hu)) / math.sqrt(2)
    d = (a / across) ** 2 + (b / into) ** 2 * (0.7 if b > 0 else 1.5)
    rise = min(1.0, 1.3 * max(0.0, 1 - d)) ** 1.3
    return high * rise * (1 + 0.12 * _swell(u * 1.3, v * 1.1, 4) + 0.06 * _swell(u, v, 2))


def _silver_hill_paint(u: float, v: float, z: float, slope: float) -> RGB | None:
    """The spur's colour: grass on its foot, brown heath higher up, bare grey earth near its crest
    where the smelter's fumes have killed all growth, and grey rocks breaking through its
    steeper slopes."""
    if z < 0.1:
        return None
    grain = 1 + 0.03 * _speckle(u, v) + 0.05 * _swell(u * 1.7, v * 1.4, 3)
    if slope > 0.6 and _swell(u * 2.3, v * 1.9, 2.2) > 0.35:
        return shade(SILVER_GRANITE, 0.92 * grain)
    wave = 0.6 * _swell(u * 1.1, v * 1.3, 3.5)
    if z < 1.4 + wave:
        return shade(SILVER_GRASS, grain)
    if z < 3.2 + wave:
        return shade(SILVER_HEATH, grain)
    return shade(SILVER_FUME_LAND, grain)


def _silver_arch_window(
    p: Painter,
    face: Face,
    s: float,
    z0: float,
    z1: float,
    wide: float,
    glass: RGB = SILVER_GLASS,
    warm: bool = False,
) -> None:
    """A tall window `wide` across about `s` along a granite wall, from its sill `z0` up to the
    crown of its round head `z1`: dressed voussoirs and a keystone round its head, iron glazing
    bars, a stone sill, and its lowest panes warm with lamplight if `warm`."""
    r = wide / 2
    spring = z1 - r

    def arc(rr: float) -> list[Point]:
        return [
            face.at(s + rr * math.cos(a), spring + rr * math.sin(a))
            for a in np.linspace(0, math.pi, 12)
        ]

    p.polygon(arc(r + 0.3) + arc(r)[::-1], face.tone(SILVER_DRESSED))
    _pane(p, face, s - 0.14, s + 0.14, z1 - 0.05, z1 + 0.36, SILVER_DRESSED, k=1.06)
    p.polygon([face.at(s + r, z0), *arc(r), face.at(s - r, z0)], face.tone(glass))
    if warm:
        _pane(p, face, s - r, s + r, z0, z0 + (z1 - z0) * 0.35, (150, 104, 62))
    p.polygon(
        [face.at(s - r, spring), face.at(s - r + wide * 0.55, z1 - 0.05), face.at(s - r, z0 + 0.6)],
        face.tone(shade(glass, 1.5)),
    )
    bar = shade(glass, 2.2)
    _rod(p, face, (s, z0), (s, z1 - 0.04), 0.05, bar)
    z = z0 + 0.55
    while z < spring + r * 0.6:
        half = r if z <= spring else math.sqrt(max(0.0, r * r - (z - spring) ** 2))
        _rod(p, face, (s - half, z), (s + half, z), 0.04, bar)
        z += 0.55
    _ledge(p, face, s - r - 0.15, s + r + 0.15, z0, 0.16, 0.16, SILVER_DRESSED)


def _silver_gable_u(
    p: Painter,
    f: Frame,
    ground: tuple[float, float, float, float],
    high: float,
    rise: float,
    rng: random.Random,
    wall: RGB = SILVER_GRANITE,
    eave: float = 0.4,
    verge: float = 0.3,
) -> tuple[Slope, Slope]:
    """A slate roof over `ground` (u0, u1, v0, v1) whose ridge runs along u, `rise` over its
    eaves `high` up, closing a gable over the shaded end wall; returns its front and back
    planes."""
    u0, u1, v0, v1 = ground
    half = (v1 - v0) / 2
    k = rise / half
    ze = high - eave * k
    run = (u1 - u0) + 2 * verge
    top = ((0.0, half + eave), (run, half + eave))
    front = Slope((u0 - verge, v0 - eave, ze), (1, 0), (0, 1), k, run, top)
    back = Slope((u1 + verge, v1 + eave, ze), (-1, 0), (0, -1), k, run, top)
    _roof_plane(p, f, back, shade(SILVER_SLATE, 0.62), "slate", rng)
    side = Face(f, u1, v0, False)
    gable = Wall(side, v1 - v0, high, high + rise)
    p.polygon(
        [side.at(0, high), side.at(v1 - v0, high), side.at(half, high + rise)], side.tone(wall)
    )
    _ashlar_courses(p, gable, high, high + rise, wall, rng)
    _roof_plane(p, f, front, SILVER_SLATE, "slate", rng)
    _caps(p, f, front, SILVER_SLATE)
    for a, b in (
        (side.at(-verge, ze), side.at(half, high + rise + 0.1)),
        (side.at(half, high + rise + 0.1), side.at(v1 - v0 + verge, ze)),
    ):
        _bar(p, a, b, 0.14 * METRE, shade(SILVER_SLATE, 0.7))
    return front, back


def _silver_gable_v(
    p: Painter,
    f: Frame,
    ground: tuple[float, float, float, float],
    high: float,
    rise: float,
    rng: random.Random,
    wall: RGB = SILVER_GRANITE,
    eave: float = 0.4,
    verge: float = 0.3,
) -> tuple[Slope, Slope]:
    """A slate roof over `ground` (u0, u1, v0, v1) whose ridge runs along v, closing a gable over
    the lit end wall; returns its right and left planes."""
    u0, u1, v0, v1 = ground
    half = (u1 - u0) / 2
    k = rise / half
    ze = high - eave * k
    run = (v1 - v0) + 2 * verge
    top = ((0.0, half + eave), (run, half + eave))
    right = Slope((u1 + eave, v0 - verge, ze), (0, 1), (-1, 0), k, run, top)
    left = Slope((u0 - eave, v1 + verge, ze), (0, -1), (1, 0), k, run, top)
    _roof_plane(p, f, left, shade(SILVER_SLATE, 0.92), "slate", rng)
    lit = Face(f, u0, v0, True)
    gable = Wall(lit, u1 - u0, high, high + rise)
    p.polygon([lit.at(0, high), lit.at(u1 - u0, high), lit.at(half, high + rise)], wall)
    _ashlar_courses(p, gable, high, high + rise, wall, rng)
    _roof_plane(p, f, right, shade(SILVER_SLATE, 0.8), "slate", rng)
    _caps(p, f, right, SILVER_SLATE)
    return right, left


def _silver_square_stack(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    z: float,
    tall: float,
    foot: float,
    head: float,
    stone: RGB,
    rng: random.Random,
) -> None:
    """A square stack of dressed granite standing on (u, v) `z` up, `tall` metres high lowered by
    CHIMNEY_SHARE, tapering from `foot` across to `head`: a plinth, courses, two bands of dark
    iron ties, a corbelled cap of three steps and the smelter's fumes drifting off it."""
    tall *= CHIMNEY_SHARE
    base = min(2.4, tall * 0.18)
    q = foot / 2 + 0.35
    _hall(p, f, (u - q, u + q, v - q, v + q), z - 0.6, z + base, shade(stone, 0.92))
    _ledge(p, Face(f, u - q, v - q, True), 0, 2 * q, z + base, 0.1, 0.18, SILVER_DRESSED)
    z0, z1 = z + base, z + tall

    def corner(su: float, sv: float, h: float) -> tuple[float, float, float]:
        t = (h - z0) / (z1 - z0)
        w = (foot + (head - foot) * t) / 2
        return u + su * w, v + sv * w, h

    lit = [corner(-1, -1, z0), corner(1, -1, z0), corner(1, -1, z1), corner(-1, -1, z1)]
    side = [corner(1, -1, z0), corner(1, 1, z0), corner(1, 1, z1), corner(1, -1, z1)]
    p.polygon([f.at(*c) for c in lit], stone)
    p.polygon([f.at(*c) for c in side], shade(stone, 0.76))
    h = z0 + 0.55
    row = 0
    while h < z1 - 1.2:
        tone = 0.86 if row % 4 else 0.8
        _bar(p, f.at(*corner(-1, -1, h)), f.at(*corner(1, -1, h)), 0.05 * METRE, shade(stone, tone))
        _bar(p, f.at(*corner(1, -1, h)), f.at(*corner(1, 1, h)), 0.05 * METRE, shade(stone, 0.62))
        if rng.random() < 0.5:
            t = rng.uniform(0.1, 0.7)
            a = corner(-1, -1, h)
            b = corner(1, -1, h)
            s0 = tuple(a[i] + (b[i] - a[i]) * t for i in range(3))
            s1 = tuple(a[i] + (b[i] - a[i]) * (t + 0.25) for i in range(3))
            _bar(
                p,
                f.at(s0[0], s0[1], s0[2] + 0.25),
                f.at(s1[0], s1[1], s1[2] + 0.25),
                0.4 * METRE,
                shade(stone, rng.choice((0.93, 1.06))),
            )
        h += 0.55
        row += 1
    for frac in (0.3, 0.62):
        h = z0 + (z1 - z0) * frac
        _bar(p, f.at(*corner(-1, -1, h)), f.at(*corner(1, -1, h)), 0.14 * METRE, SILVER_IRON)
        _bar(p, f.at(*corner(1, -1, h)), f.at(*corner(1, 1, h)), 0.14 * METRE, SILVER_IRON)
    for k, (dz, grow) in enumerate(((1.1, 0.12), (0.7, 0.24), (0.35, 0.34))):
        h = z1 - dz
        w = head / 2 + grow
        _hall(
            p,
            f,
            (u - w, u + w, v - w, v + w),
            h,
            h + 0.35 + (0.35 if k == 2 else 0),
            shade(SILVER_DRESSED, 0.95),
            shade(SILVER_DRESSED, 1.05),
        )
    top = z1 + 0.35
    inner = head / 2 - 0.05
    p.polygon(
        [
            f.at(u - inner, v - inner, top),
            f.at(u + inner, v - inner, top),
            f.at(u + inner, v + inner, top),
            f.at(u - inner, v + inner, top),
        ],
        SILVER_DARK,
    )
    x, y = f.at(u, v, top)
    _silver_fumes(p, x, y, 2.0, SILVER_SMOKE, 4)


def _silver_tower(
    p: Painter,
    f: Frame,
    ground: tuple[float, float, float, float],
    high: float,
    rng: random.Random,
) -> tuple[float, float, float]:
    """A Malakow tower over the shaft: a square keep of coursed granite `high` to its cornice on
    `ground` (u0, u1, v0, v1), each wall split into three bays by pilaster strips, a tall arched
    window in every bay on two floors and a great arched door for the tubs in the middle of each
    wall at its foot, a frieze of little round arches under a crenellated parapet with corner
    turrets; returns the middle of its battlements (u, v, z)."""
    u0, u1, v0, v1 = ground
    wide, deep = u1 - u0, v1 - v0
    um, vm = (u0 + u1) / 2, (v0 + v1) / 2
    lit, side = _hall(p, f, ground, 0, high, SILVER_GRANITE)
    for face, width in ((lit, wide), (side, deep)):
        _ashlar_courses(p, Wall(face, width, high), 1.0, high, SILVER_GRANITE, rng, 0.55)
        _pane(p, face, 0, width, 0, 1.0, SILVER_PLINTH)
        _ledge(p, face, -0.05, width + 0.05, 1.05, 0.18, 0.22, SILVER_DRESSED)
        bay = width / 3
        for k in range(4):
            s = k * bay
            half = 0.45 if k in (0, 3) else 0.3
            s0, s1 = max(0.0, s - half), min(width, s + half)
            _pane(p, face, s0, s1, 1.05, high - 1.6, SILVER_DRESSED, o=0.12, k=0.98)
            end = s1 if face.lit else s0
            p.polygon(
                [
                    face.at(end, 1.05),
                    face.at(end, 1.05, 0.12),
                    face.at(end, high - 1.6, 0.12),
                    face.at(end, high - 1.6),
                ],
                shade(SILVER_DRESSED, 0.72 if face.lit else 0.62),
            )
        for k in range(3):
            s = (k + 0.5) * bay
            if k == 1:
                _silver_portal(p, face, s, 2.6 if face.lit else 2.0, 4.0 if face.lit else 3.2)
            else:
                _silver_arch_window(p, face, s, 1.9, 4.4, 1.0)
            _silver_arch_window(p, face, s, 5.6, 9.2, 1.1, warm=(k == 1 and not face.lit))
            _silver_arch_window(p, face, s, 10.2, 12.4, 0.9)
        for z in (5.1, 9.8):
            _ledge(p, face, 0, width, z, 0.14, 0.18, SILVER_DRESSED)
        s = 0.15
        while s < width - 0.5:
            arc = [
                face.at(s + 0.3 + 0.3 * math.cos(a), high - 1.35 + 0.25 * math.sin(a), 0.06)
                for a in np.linspace(0, math.pi, 7)
            ]
            p.polygon(
                [
                    face.at(s, high - 1.55, 0.06),
                    *arc[::-1],
                    face.at(s + 0.6, high - 1.55, 0.06),
                    face.at(s + 0.6, high - 0.7, 0.06),
                    face.at(s, high - 0.7, 0.06),
                ],
                face.tone(SILVER_DRESSED, 0.97),
            )
            p.polygon(
                [
                    face.at(s + 0.06, high - 1.55, 0.06),
                    *[(x, y) for x, y in arc[1:-1]][::-1],
                    face.at(s + 0.54, high - 1.55, 0.06),
                ],
                face.tone(SILVER_GRANITE, 0.7),
            )
            s += 0.62
        _shadow(p, face, 0, width, high - 1.75, high - 0.7, 0.18)
    parapet = (u0 - 0.35, u1 + 0.35, v0 - 0.35, v1 + 0.35)
    plit, pside = _hall(p, f, parapet, high - 0.7, high + 0.8, SILVER_DRESSED)
    for face in (plit, pside):
        _rod(p, face, (0, high - 0.6), (wide + 0.7, high - 0.6), 0.08, shade(SILVER_DRESSED, 0.7))
    pu0, pu1, pv0, pv1 = parapet
    deck = (pu0 + 0.5, pu1 - 0.5, pv0 + 0.5, pv1 - 0.5)
    p.polygon(
        [
            f.at(pu0, pv0, high + 0.8),
            f.at(pu1, pv0, high + 0.8),
            f.at(pu1, pv1, high + 0.8),
            f.at(pu0, pv1, high + 0.8),
        ],
        shade(SILVER_DRESSED, 1.05),
    )
    p.polygon(
        [
            f.at(deck[0], deck[2], high + 0.8),
            f.at(deck[1], deck[2], high + 0.8),
            f.at(deck[1], deck[3], high + 0.8),
            f.at(deck[0], deck[3], high + 0.8),
        ],
        shade(SILVER_PLINTH, 0.9),
    )
    for u in np.linspace(pu0 + 1.2, pu1 - 1.2, 4):
        _hall(
            p,
            f,
            (u - 0.32, u + 0.32, pv1 - 0.5, pv1),
            high + 0.8,
            high + 1.6,
            SILVER_DRESSED,
            shade(SILVER_DRESSED, 1.08),
        )
    for v in np.linspace(pv0 + 1.2, pv1 - 1.2, 4):
        _hall(
            p,
            f,
            (pu0, pu0 + 0.5, v - 0.32, v + 0.32),
            high + 0.8,
            high + 1.6,
            SILVER_DRESSED,
            shade(SILVER_DRESSED, 1.08),
        )
    _silver_turret(p, f, pu0, pv1, high)
    return um, vm, high + 0.8


def _silver_battlements(
    p: Painter, f: Frame, ground: tuple[float, float, float, float], high: float
) -> None:
    """The near merlons of the Malakow tower's parapet and three of its corner turrets, drawn
    over what stands on its roof."""
    u0, u1, v0, v1 = ground
    pu0, pu1, pv0, pv1 = u0 - 0.35, u1 + 0.35, v0 - 0.35, v1 + 0.35
    _silver_turret(p, f, pu1, pv1, high)
    _silver_turret(p, f, pu0, pv0, high)
    for v in np.linspace(pv1 - 1.2, pv0 + 1.2, 4):
        _hall(
            p,
            f,
            (pu1 - 0.5, pu1, v - 0.32, v + 0.32),
            high + 0.8,
            high + 1.6,
            SILVER_DRESSED,
            shade(SILVER_DRESSED, 1.08),
        )
    for u in np.linspace(pu0 + 1.2, pu1 - 1.2, 4):
        _hall(
            p,
            f,
            (u - 0.32, u + 0.32, pv0, pv0 + 0.5),
            high + 0.8,
            high + 1.6,
            SILVER_DRESSED,
            shade(SILVER_DRESSED, 1.08),
        )
    _silver_turret(p, f, pu1, pv0, high)


def _silver_portal(p: Painter, face: Face, s: float, wide: float, tall: float) -> None:
    """The great arched door the tubs come out of the tower by, open on the lamplit shaft
    landing, under rusticated voussoirs."""
    r = wide / 2
    spring = tall - r

    def arc(rr: float) -> list[Point]:
        return [
            face.at(s + rr * math.cos(a), spring + rr * math.sin(a))
            for a in np.linspace(0, math.pi, 14)
        ]

    p.polygon(
        [face.at(s + r + 0.5, 0), *arc(r + 0.5), face.at(s - r - 0.5, 0)], face.tone(SILVER_DRESSED)
    )
    for a in np.linspace(0.15, math.pi - 0.15, 7):
        _rod(
            p,
            face,
            (s + r * math.cos(a), spring + r * math.sin(a)),
            (s + (r + 0.5) * math.cos(a), spring + (r + 0.5) * math.sin(a)),
            0.04,
            shade(SILVER_DRESSED, 0.7),
        )
    p.polygon([face.at(s + r, 0), *arc(r), face.at(s - r, 0)], SILVER_DARK)
    _pane(p, face, s - r * 0.6, s + r * 0.6, 0, 0.5, (70, 56, 44))
    _pane(p, face, s - r * 0.2, s + r * 0.3, 1.6, 2.4, (150, 108, 60))
    _pane(p, face, s - 0.12, s + 0.12, 1.9, 2.2, SILVER_HEAT)


def _silver_headframe(
    p: Painter, f: Frame, u: float, v: float, z: float, rope_to: tuple[float, float, float]
) -> None:
    """A steel frame on the tower's battlements painted silver, carrying two sheaves side by
    side whose ropes run back to the winding engine and down into the shaft: four legs braced up
    to the bearings, a raking strut on each side against the pull of the ropes."""
    hub = z + 5.0
    r = 2.3
    steel, dark = SILVER_STEEL, shade(SILVER_STEEL, 0.66)
    rope = (44, 44, 48)
    for su in (-1.9, 1.9):
        _bar(p, f.at(u + su, v + 2.4, z), f.at(u + su, v + 0.2, hub), 0.26 * METRE, dark)
        _bar(p, f.at(u + su, v + 4.6, z), f.at(u + su, v + 0.4, hub - 0.3), 0.24 * METRE, dark)
        _bar(p, f.at(u + su, v + 2.4, z + 2.2), f.at(u + su, v + 3.9, z + 1.0), 0.1 * METRE, dark)
    _bar(p, f.at(u - 1.9, v + 2.4, z + 2.2), f.at(u + 1.9, v + 2.4, z + 2.2), 0.14 * METRE, dark)
    rx, ry, rz = rope_to
    for su in (-1.0, 1.0):
        _bar(
            p,
            f.at(u + su, v + r * 0.96, hub + r * 0.3),
            f.at(rx + su * 0.8, ry, rz),
            0.08 * METRE,
            rope,
        )
    for su in (-1.0, 1.0):
        _sheave(p, u + su, v, hub, r, SILVER_METAL, 10, along_v=True)
        _bar(p, f.at(u + su, v - r, hub), f.at(u + su, v - r, z), 0.08 * METRE, rope)
    _bar(p, f.at(u - 2.0, v, hub), f.at(u + 2.0, v, hub), 0.18 * METRE, dark)
    for su in (-1.9, 1.9):
        _bar(
            p,
            f.at(u + su, v - 2.4, z),
            f.at(u + su, v - 0.2, hub),
            0.28 * METRE,
            steel if su < 0 else shade(steel, 0.86),
        )
        _bar(
            p,
            f.at(u + su, v - 2.4, z + 2.2),
            f.at(u + su, v + 2.4, z + 2.2),
            0.12 * METRE,
            shade(steel, 0.9),
        )
        _bar(
            p,
            f.at(u + su, v - 2.4, z),
            f.at(u + su, v + 1.1, z + 3.6),
            0.09 * METRE,
            shade(steel, 0.9),
        )
    _bar(p, f.at(u - 1.9, v - 2.4, z + 2.2), f.at(u + 1.9, v - 2.4, z + 2.2), 0.14 * METRE, steel)
    for su in (-1.9, 1.9):
        x, y = f.at(u + su, v, hub)
        q = 0.3 * METRE
        p.blob(x - q, y - q, x + q, y + q, shade(steel, 1.1))
    for su, sv, zz in ((-1.0, -0.8, hub + 1.7), (1.0, 0.6, hub + 2.1), (-1.0, -1.9, hub - 0.9)):
        x, y = f.at(u + su, v + sv, zz)
        _glint(p, x, y, 0.5 * METRE)


def _silver_engine_house(
    p: Painter,
    f: Frame,
    ground: tuple[float, float, float, float],
    high: float,
    rng: random.Random,
) -> tuple[float, float, float]:
    """The winding engine house behind the tower: a long hall of coursed granite under a slate
    roof whose ridge runs back from the tower, tall arched windows along its side lit by the
    engine's lamps; returns where the winding ropes come in under its roof."""
    u0, u1, v0, v1 = ground
    deep = v1 - v0
    _, side = _hall(p, f, ground, 0, high, SILVER_GRANITE)
    _ashlar_courses(p, Wall(side, deep, high), 0.9, high, SILVER_GRANITE, rng)
    _pane(p, side, 0, deep, 0, 0.9, SILVER_PLINTH)
    _ledge(p, side, 0, deep, 0.95, 0.14, 0.18, SILVER_DRESSED)
    for s in (deep * 0.22, deep * 0.5, deep * 0.78):
        _silver_arch_window(p, side, s, 1.6, high - 1.0, 1.3, warm=True)
    _ledge(p, side, -0.05, deep + 0.05, high, 0.2, 0.25, SILVER_DRESSED)
    rise = 2.6
    _silver_gable_v(p, f, ground, high, rise, rng)
    return (u0 + u1) / 2, v0 + 1.6, high + rise - 0.5


def _silver_furnace(p: Painter, f: Frame, u0: float, u1: float, v0: float, v1: float) -> None:
    """A reverberatory furnace inside the smelting house: a long low hearth of firebrick bound
    with iron buckstays, its working door glowing white-hot and its fire door glowing below."""
    lit, _ = _hall(p, f, (u0, u1, v0, v1), 0, 2.2, SILVER_BRICK, shade(SILVER_BRICK, 0.8))
    long = u1 - u0
    for s in np.linspace(0.15, long - 0.15, 5):
        _rod(p, lit, (s, 0), (s, 2.4), 0.14, SILVER_IRON, 0.06)
    for s, w, z0, z1 in ((long * 0.62, 0.9, 0.9, 1.6), (long * 0.22, 0.6, 0.3, 0.8)):
        _pane(p, lit, s - w / 2 - 0.1, s + w / 2 + 0.1, z0 - 0.1, z1 + 0.1, SILVER_IRON)
        _pane(p, lit, s - w / 2, s + w / 2, z0, z1, SILVER_FIRE)
        _pane(p, lit, s - w / 3, s + w / 3, z0 + 0.1, z1 - 0.15, SILVER_HEAT)
    x, y = lit.at(long * 0.62, 0.0, 1.2)
    p.soft(
        [(x - 1.4 * METRE, y - 0.35 * METRE, x + 1.4 * METRE, y + 0.35 * METRE)],
        SILVER_FIRE,
        0.55,
        0.3 * METRE,
    )


def _silver_cupel(p: Painter, f: Frame, u: float, v: float) -> None:
    """The cupellation hearth the silver is refined on: a round furnace under a low brick dome,
    its door glowing white where the lead burns off the bright silver."""
    _turned3(
        p, f, (u, v, 0), [(0.0, 1.4), (1.2, 1.4), (1.6, 1.25), (2.2, 0.8), (2.5, 0.2)], SILVER_BRICK
    )
    face = Face(f, u - 0.7, v - 1.35, True)
    _pane(p, face, 0.1, 1.3, 0.5, 1.2, SILVER_IRON)
    _pane(p, face, 0.2, 1.2, 0.6, 1.1, SILVER_HEAT)
    x, y = face.at(0.7, 0.85)
    _glint(p, x, y, 0.4 * METRE)


def _silver_smelter(
    p: Painter,
    f: Frame,
    ground: tuple[float, float, float, float],
    high: float,
    rng: random.Random,
) -> None:
    """The smelting house: a long hall of granite open along its lit side between piers on its
    reverberatory furnaces and the cupellation hearth, glowing in the gloom, under a slate roof with
    the furnaces' own square stacks of blue brick rising through it, a round window in the gable of
    its end wall."""
    u0, u1, v0, v1 = ground
    long, deep = u1 - u0, v1 - v0
    lit, side = _hall(p, f, ground, 0, high, SILVER_GRANITE)
    bays = 4
    bay = long / bays
    pier = 0.8
    for b in range(bays):
        s0, s1 = b * bay + pier / 2, (b + 1) * bay - pier / 2
        if b == 0:
            s0 = pier
        if b == bays - 1:
            s1 = long - pier
        opening = [lit.at(s0, 0), lit.at(s1, 0), lit.at(s1, high - 1.1), lit.at(s0, high - 1.1)]
        p.polygon(opening, (40, 34, 32))
    _ashlar_courses(p, Wall(side, deep, high), 0.8, high, SILVER_GRANITE, rng)
    _pane(p, side, 0, deep, 0, 0.8, SILVER_PLINTH)
    _silver_arch_window(p, side, deep * 0.3, 1.4, 4.0, 1.0)
    _silver_door(p, side, deep * 0.72, 1.6, 2.8)
    _silver_interior(p, f, ground, high, bays, pier)
    for b in range(bays + 1):
        s = min(max(b * bay, pier / 2), long - pier / 2)
        _pane(p, lit, s - pier / 2, s + pier / 2, 0, high, SILVER_GRANITE)
        _ashlar_courses(
            p,
            Wall(Face(f, u0 + s - pier / 2, v0, True), pier, high),
            0,
            high - 1.1,
            SILVER_GRANITE,
            rng,
            0.45,
        )
        if b < bays:
            _shadow(p, lit, s + pier / 2, s + pier / 2 + 0.4, 0, high - 1.1, 0.2)
    _pane(p, lit, 0, long, high - 1.1, high, SILVER_DRESSED)
    _rod(p, lit, (0, high - 1.1), (long, high - 1.1), 0.06, shade(SILVER_DRESSED, 0.7))
    _ledge(p, lit, -0.05, long + 0.05, high, 0.2, 0.25, SILVER_DRESSED)
    _ledge(p, side, -0.05, deep + 0.05, high, 0.2, 0.25, SILVER_DRESSED)
    _, back = _silver_gable_u(p, f, ground, high, 2.6, rng)
    ox, oy = side.at(deep / 2, high + 1.2)
    q = 0.55 * METRE
    p.ellipse(ox - q * 1.4, oy - q * 1.4, ox + q * 1.4, oy + q * 1.4, side.tone(SILVER_DRESSED))
    p.ellipse(ox - q, oy - q, ox + q, oy + q, side.tone(SILVER_GLASS))
    for su in (u0 + long * 0.3, u0 + long * 0.75):
        _silver_brick_stack(p, f, back, su, v1 - 1.6, high + 4.6)


def _silver_brick_stack(p: Painter, f: Frame, roof: Slope, u: float, v: float, top: float) -> None:
    """A furnace's square stack of blue engineering brick rising through the back of a roof to
    `top`, bound with iron, a thin fume leaving it."""
    q = 0.55
    foot = roof.height(u, v - q)
    lit, side = _hall(p, f, (u - q, u + q, v - q, v + q), foot - 0.5, top, SILVER_BLUE_BRICK)
    for face in (lit, side):
        for z in np.arange(foot + 0.6, top - 0.5, 1.2):
            _rod(p, face, (0, z), (2 * q, z), 0.07, SILVER_IRON)
    _hall(
        p,
        f,
        (u - q - 0.1, u + q + 0.1, v - q - 0.1, v + q + 0.1),
        top - 0.4,
        top,
        shade(SILVER_BLUE_BRICK, 0.8),
        SILVER_DARK,
    )
    x, y = f.at(u, v, top)
    _silver_fumes(p, x, y, 0.9, SILVER_SMOKE, 3)


def _silver_door(p: Painter, face: Face, s: float, wide: float, tall: float) -> None:
    """A boarded door of dark timber in a dressed granite frame."""
    _pane(p, face, s - wide / 2 - 0.2, s + wide / 2 + 0.2, 0, tall + 0.2, SILVER_DRESSED)
    _pane(p, face, s - wide / 2, s + wide / 2, 0, tall, SILVER_TIMBER)
    for k in range(1, 5):
        x = s - wide / 2 + wide * k / 5
        _rod(p, face, (x, 0.05), (x, tall - 0.05), 0.03, shade(SILVER_TIMBER, 0.7))
    for z in (0.5, tall - 0.5):
        _rod(p, face, (s - wide / 2, z), (s + wide / 2, z), 0.08, SILVER_IRON)


def _silver_interior(
    p: Painter,
    f: Frame,
    ground: tuple[float, float, float, float],
    high: float,
    bays: int,
    pier: float,
) -> None:
    """The gloom inside the smelting house seen between its piers: its back wall, the
    reverberatory furnaces glowing and the cupellation hearth."""
    u0, u1, v0, v1 = ground
    lit = Face(f, u0, v0, True)
    long = u1 - u0
    window = [
        lit.at(pier, 0),
        lit.at(long - pier, 0),
        lit.at(long - pier, high - 1.1),
        lit.at(pier, high - 1.1),
    ]
    with _seen_through(p, window):
        back = Face(f, u0, v1 - 0.4, True)
        _pane(p, back, 0, long, 0, high + 2, (56, 50, 48))
        p.polygon(
            [f.at(u0, v0, 0), f.at(u1, v0, 0), f.at(u1, v1, 0), f.at(u0, v1, 0)], (64, 56, 52)
        )
        _silver_furnace(p, f, u0 + 0.9, u0 + long * 0.42, v0 + 1.6, v1 - 0.7)
        _silver_furnace(p, f, u0 + long * 0.48, u0 + long * 0.74, v0 + 1.6, v1 - 0.7)
        _silver_cupel(p, f, u1 - 1.5, v0 + 3.0)
        p.glaze(
            [
                lit.at(0, high - 1.1),
                lit.at(long, high - 1.1),
                lit.at(long, high - 2.4),
                lit.at(0, high - 2.4),
            ],
            (20, 16, 18),
            0.4,
        )


def _silver_flue(
    p: Painter,
    f: Frame,
    start: tuple[float, float],
    end: tuple[float, float],
    rng: random.Random,
) -> None:
    """The long flue that carries the smelter's fumes up the spur to the stack: a tunnel of
    rough granite 1.6 m wide under a rounded top, laid on the ground from (u, v) `start` to
    `end`, its side to the light showing its courses."""
    w, high = 0.8, 1.2
    (u0, v0), (u1, v1) = start, end
    long = math.hypot(u1 - u0, v1 - v0)
    du, dv = (u1 - u0) / long, (v1 - v0) / long
    nu, nv = dv, -du
    if nu - nv < 0:
        nu, nv = -nu, -nv
    steps = max(2, int(long / 0.4))
    path = [(u0 + du * long * k / steps, v0 + dv * long * k / steps) for k in range(steps + 1)]

    def at(t: float, z: float) -> list[tuple[float, float, float]]:
        out = []
        for u, v in path:
            ground = _silver_hill(u + nu * w, v + nv * w)
            out.append((u + nu * w * t, v + nv * w * t, ground + z))
        return out

    wall = at(1.0, 0.0) + at(1.0, high)[::-1]
    p.polygon([f.at(*q) for q in wall], shade(SILVER_GRANITE, 0.72))
    for frac in (0.33, 0.66):
        line = [f.at(*q) for q in at(1.0, high * frac)]
        for a, b in pairwise(line):
            _bar(p, a, b, 0.04 * METRE, shade(SILVER_GRANITE, 0.58))
    for t0, t1, tone in ((1.0, 0.45, 0.86), (0.45, -0.2, 1.0), (-0.2, -1.0, 1.1)):
        strip = at(t0, high + 0.4 * (1 - t0 * t0)) + at(t1, high + 0.4 * (1 - t1 * t1))[::-1]
        p.polygon([f.at(*q) for q in strip], shade(SILVER_GRANITE, tone))
    for k in range(2, steps, 3):
        if rng.random() < 0.6:
            a = at(1.0, rng.uniform(0.2, 0.9))
            _bar(
                p,
                f.at(*a[k]),
                f.at(*a[min(k + 1, steps)]),
                0.24 * METRE,
                shade(SILVER_GRANITE, rng.choice((0.64, 0.8))),
            )
    for k in range(3, steps, 5):
        top = at(0.0, high + 0.42)[k]
        _bar(
            p,
            f.at(*top),
            f.at(top[0] + nu * 0.9, top[1] + nv * 0.9, top[2] - 0.35),
            0.12 * METRE,
            shade(SILVER_GRANITE, 0.8),
        )


def _silver_buddle(p: Painter, f: Frame, u: float, v: float, r: float) -> None:
    """A round buddle the crushed ore is washed in: a shallow ring of granite kerb round a floor
    of grey slime sloping out from a raised middle, where the slurry runs in, the heavy galena
    settling near it in a dark ring, swept by four arms of brushes turning on an iron post."""
    _gas_drum(p, f, u, v, r, 0, 0.5, SILVER_DRESSED)
    _gas_disc(p, f, u, v, r, 0.5, shade(SILVER_DRESSED, 1.05))
    _gas_disc(p, f, u, v, r - 0.3, 0.5, SILVER_SLIME)
    _gas_disc(p, f, u, v, r * 0.55, 0.52, shade(SILVER_SLIME, 0.86))
    _gas_disc(p, f, u, v, r * 0.38, 0.54, SILVER_GALENA)
    _gas_disc(p, f, u, v, r * 0.2, 0.6, shade(SILVER_SLIME, 1.08))
    for k in range(4):
        t = k * math.pi / 2 + 0.4
        a = f.at(u, v, 0.95)
        b = f.at(u + (r - 0.4) * math.cos(t), v + (r - 0.4) * math.sin(t), 0.75)
        _bar(p, a, b, 0.12 * METRE, SILVER_TIMBER)
        _bar(p, (b[0], b[1] + 0.05), (a[0], a[1] + 0.25), 0.05 * METRE, (60, 52, 44))
    _bar(p, f.at(u, v, 0.5), f.at(u, v, 1.6), 0.16 * METRE, SILVER_IRON)


def _silver_launder(p: Painter, f: Frame, points: list[tuple[float, float, float]]) -> None:
    """A boarded trough on trestles carrying grey slurry along the (u, v, z) `points`."""
    for a, b in pairwise(points):
        for t in (0.0, 0.5, 1.0):
            u, v, z = (a[i] + (b[i] - a[i]) * t for i in range(3))
            _bar(p, f.at(u, v, 0), f.at(u, v, z), 0.12 * METRE, shade(SILVER_TIMBER, 0.8))
        _bar(p, f.at(*a), f.at(*b), 0.55 * METRE, SILVER_TIMBER)
        _bar(
            p,
            f.at(a[0], a[1], a[2] + 0.12),
            f.at(b[0], b[1], b[2] + 0.12),
            0.3 * METRE,
            SILVER_SLIME,
        )


def _silver_ingot(p: Painter, f: Frame, u: float, v: float, z: float, along_u: bool) -> None:
    """A cast bar of polished silver 0.58 m long lying at (u, v) `z` up, its sides tapering in to
    its top, which shines."""
    half, thin, high = (0.29, 0.12, 0.15) if along_u else (0.12, 0.29, 0.15)
    inset = 0.04
    bottom = [
        (u - half, v - thin),
        (u + half, v - thin),
        (u + half, v + thin),
        (u - half, v + thin),
    ]
    top = [
        (u - half + inset, v - thin + inset),
        (u + half - inset, v - thin + inset),
        (u + half - inset, v + thin - inset),
        (u - half + inset, v + thin - inset),
    ]
    p.polygon(
        [
            f.at(*bottom[0], z),
            f.at(*bottom[1], z),
            f.at(*top[1], z + high),
            f.at(*top[0], z + high),
        ],
        shade(SILVER_METAL, 0.9),
    )
    p.polygon(
        [
            f.at(*bottom[1], z),
            f.at(*bottom[2], z),
            f.at(*top[2], z + high),
            f.at(*top[1], z + high),
        ],
        shade(SILVER_METAL, 0.66),
    )
    p.polygon([f.at(*c, z + high) for c in top], SILVER_SHINE)


def _silver_trolley(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """A stout flat trolley of iron 3 m long on four small wheels on the rails at (u, v), stacked
    high with polished silver bars in crossing layers, glinting."""
    m = METRE
    for du in (-1.0, 1.0):
        x, y = f.at(u + du, v + 0.7, 0.3)
        p.ellipse(x - 0.3 * m, y - 0.3 * m, x + 0.3 * m, y + 0.3 * m, SILVER_IRON)
    _hall(
        p,
        f,
        (u - 1.5, u + 1.5, v - 0.8, v + 0.8),
        0.35,
        0.65,
        (66, 62, 60),
        shade(SILVER_TIMBER, 1.1),
    )
    layers = (
        (True, 5, 6),
        (False, 10, 2),
        (True, 4, 5),
        (False, 8, 2),
        (True, 3, 4),
        (False, 6, 1),
        (True, 2, 2),
    )
    for level, (along_u, nu, nv) in enumerate(layers):
        z = 0.65 + level * 0.15
        for j in reversed(range(nv)):
            for i in range(nu):
                if along_u:
                    du, dv = (i - (nu - 1) / 2) * 0.6, (j - (nv - 1) / 2) * 0.26
                else:
                    du, dv = (i - (nu - 1) / 2) * 0.26, (j - (nv - 1) / 2) * 0.6
                _silver_ingot(p, f, u + du, v + dv, z, along_u)
    for du, dv, z, size in (
        (-1.1, -0.6, 0.85, 0.55),
        (0.5, -0.2, 1.2, 0.6),
        (-0.1, 0.0, 1.75, 0.75),
        (1.0, -0.6, 0.9, 0.4),
    ):
        x, y = f.at(u + du, v + dv, z)
        _glint(p, x, y, size * m)
    for du in (-1.0, 1.0):
        x, y = f.at(u + du, v - 0.7, 0.3)
        p.ellipse(x - 0.3 * m, y - 0.3 * m, x + 0.3 * m, y + 0.3 * m, SILVER_IRON)
        p.blob(x - 0.1 * m, y - 0.1 * m, x + 0.1 * m, y + 0.1 * m, (140, 144, 150))


def _silver_track(p: Painter, f: Frame, a: tuple[float, float], b: tuple[float, float]) -> None:
    """A narrow-gauge track of light rails on sleepers along the ground from (u, v) `a` to
    `b`."""
    m = METRE
    (au, av), (bu, bv) = a, b
    long = math.hypot(bu - au, bv - av)
    nu, nv = -(bv - av) / long, (bu - au) / long
    for k in range(int(long / 0.7)):
        t = (k + 0.5) * 0.7 / long
        u, v = au + (bu - au) * t, av + (bv - av) * t
        _bar(
            p,
            f.at(u + nu * 0.55, v + nv * 0.55),
            f.at(u - nu * 0.55, v - nv * 0.55),
            0.22 * m,
            (78, 64, 52),
        )
    for side in (0.32, -0.32):
        _bar(
            p,
            f.at(au + nu * side, av + nv * side, 0.08),
            f.at(bu + nu * side, bv + nv * side, 0.08),
            0.09 * m,
            (150, 150, 156),
        )


def _vault_guard(p: Painter, f: Frame, u: float, v: float) -> None:
    """A guard 1.8 m tall in a dark blue coat with silver buttons and a peaked cap, a
    carbine at his shoulder."""
    m = METRE
    x, y = f.at(u, v)
    coat = (40, 48, 72)
    p.blob(x - 0.4 * m, y - 0.15 * m, x + 0.5 * m, y + 0.2 * m, (60, 62, 60), 120)
    _bar(p, (x - 0.12 * m, y), (x - 0.1 * m, y - 0.9 * m), 0.17 * m, (34, 34, 38))
    _bar(p, (x + 0.12 * m, y), (x + 0.1 * m, y - 0.9 * m), 0.17 * m, (30, 30, 34))
    p.polygon(
        [
            (x - 0.3 * m, y - 0.75 * m),
            (x + 0.3 * m, y - 0.75 * m),
            (x + 0.24 * m, y - 1.55 * m),
            (x - 0.24 * m, y - 1.55 * m),
        ],
        coat,
    )
    p.polygon(
        [
            (x - 0.3 * m, y - 0.75 * m),
            (x - 0.05 * m, y - 0.75 * m),
            (x - 0.05 * m, y - 1.55 * m),
            (x - 0.24 * m, y - 1.55 * m),
        ],
        shade(coat, 1.3),
    )
    for k in range(3):
        p.blob(
            x - 0.03 * m,
            y - (1.0 + 0.15 * k) * m - 0.03 * m,
            x + 0.03 * m,
            y - (1.0 + 0.15 * k) * m + 0.03 * m,
            SILVER_SHINE,
        )
    p.blob(x - 0.13 * m, y - 1.9 * m, x + 0.13 * m, y - 1.58 * m, (222, 182, 150))
    p.polygon(
        [
            (x - 0.17 * m, y - 1.86 * m),
            (x + 0.17 * m, y - 1.86 * m),
            (x + 0.15 * m, y - 2.08 * m),
            (x - 0.15 * m, y - 2.08 * m),
        ],
        coat,
    )
    _bar(p, (x - 0.22 * m, y - 1.86 * m), (x + 0.05 * m, y - 1.84 * m), 0.06 * m, (24, 24, 28))
    _bar(p, (x + 0.3 * m, y - 0.7 * m), (x + 0.22 * m, y - 2.3 * m), 0.08 * m, (70, 58, 46))


def _silver_bell_turret(p: Painter, f: Frame, u: float, v: float, z: float) -> None:
    """The bell turret on the mine house's ridge that calls each shift down: a plastered base,
    an open belfry on four posts with the silver bell hanging in it, and over it a cupola of
    beaten silver swelling like a bell itself up to a little lantern, a spire and a silver vane,
    shining in the sun."""
    m = METRE
    q = 0.95
    lit, side = _hall(p, f, (u - q, u + q, v - q, v + q), z - 1.5, z + 0.2, SILVER_PLASTER)
    for face in (lit, side):
        _ledge(p, face, -0.06, 2 * q + 0.06, z + 0.2, 0.12, 0.16, SILVER_DRESSED)
    back = Face(f, u - q, v + q - 0.12, True)
    inner = Face(f, u - q + 0.12, v - q, False)
    _pane(p, back, 0.0, 2 * q, z + 0.2, z + 2.3, (46, 50, 62))
    _pane(p, inner, 0.0, 2 * q, z + 0.2, z + 2.3, (34, 38, 48))
    _rod(p, back, (0.2, z + 1.95), (2 * q - 0.2, z + 1.95), 0.14, SILVER_TIMBER, -0.9)
    _silver_chrome(
        p,
        f,
        (u, v, z + 0.55),
        [(0.0, 0.62), (0.1, 0.6), (0.35, 0.44), (0.9, 0.34), (1.2, 0.24), (1.32, 0.0)],
    )
    for su, sv in ((q, q), (-q, -q), (q, -q)):
        tone = SILVER_PLASTER if sv < 0 and su < 0 else shade(SILVER_PLASTER, 0.86)
        _bar(
            p,
            f.at(u + su * 0.88, v + sv * 0.88, z + 0.2),
            f.at(u + su * 0.88, v + sv * 0.88, z + 2.3),
            0.24 * m,
            tone,
        )
    for face in (Face(f, u - q, v - q, True), Face(f, u + q, v - q, False)):
        arc = [
            face.at(q + (q - 0.2) * math.cos(a), z + 1.75 + 0.42 * math.sin(a))
            for a in np.linspace(0, math.pi, 9)
        ]
        p.polygon(
            [
                face.at(2 * q, z + 1.75),
                face.at(2 * q, z + 2.35),
                face.at(0, z + 2.35),
                face.at(0, z + 1.75),
                *arc[::-1],
            ],
            face.tone(SILVER_PLASTER),
        )
    _hall(
        p,
        f,
        (u - q - 0.14, u + q + 0.14, v - q - 0.14, v + q + 0.14),
        z + 2.35,
        z + 2.6,
        SILVER_DRESSED,
        SILVER_DRESSED,
    )
    _silver_chrome(
        p,
        f,
        (u, v, z + 2.6),
        [(0.0, 1.22), (0.25, 1.3), (0.6, 1.18), (1.0, 0.8), (1.3, 0.48), (1.5, 0.36), (1.62, 0.0)],
    )
    for su, sv in ((-0.18, 0.18), (0.18, -0.18), (-0.18, -0.18), (0.18, 0.18)):
        _bar(
            p, f.at(u + su, v + sv, z + 4.0), f.at(u + su, v + sv, z + 4.6), 0.07 * m, SILVER_METAL
        )
    _silver_chrome(
        p, f, (u, v, z + 4.6), [(0.0, 0.34), (0.2, 0.3), (0.45, 0.14), (0.7, 0.04), (0.8, 0.0)]
    )
    tip = z + 5.3
    _bar(p, f.at(u, v, tip - 0.1), f.at(u, v, tip + 1.3), 0.08 * m, SILVER_METAL)
    x, y = f.at(u, v, tip + 0.25)
    p.blob(x - 0.17 * m, y - 0.17 * m, x + 0.17 * m, y + 0.17 * m, SILVER_SHINE)
    vx, vy = f.at(u, v, tip + 1.0)
    p.polygon(
        [
            (vx - 0.75 * m, vy - 0.04 * m),
            (vx + 0.75 * m, vy - 0.34 * m),
            (vx + 0.66 * m, vy + 0.08 * m),
        ],
        SILVER_METAL,
    )
    for du, dv, dz, size in ((-0.7, -0.5, 3.3, 0.7), (-0.25, -0.2, 4.75, 0.42)):
        x, y = f.at(u + du, v + dv, z + dz)
        _glint(p, x, y, size * m)


def _silver_mine_house(
    p: Painter,
    f: Frame,
    ground: tuple[float, float, float, float],
    rng: random.Random,
) -> None:
    """The mine house where the miners gather and the silver is kept: two storeys of white
    plaster on a granite plinth with granite quoins and window surrounds, its strongroom door of
    riveted iron on the lit side beside barred windows, under a steep hipped roof of slate with
    two dormers and the bell turret on its ridge."""
    u0, u1, v0, v1 = ground
    wide, deep = u1 - u0, v1 - v0
    high = 6.0
    lit, side = _hall(p, f, ground, 0, high, SILVER_PLASTER)
    for face, width in ((lit, wide), (side, deep)):
        _pane(p, face, 0, width, 0, 0.7, SILVER_PLINTH)
        _ledge(p, face, -0.03, width + 0.03, 0.75, 0.1, 0.14, SILVER_DRESSED)
        z, k = 0.75, 0
        while z + 0.42 <= high - 0.3:
            w = 0.6 if k % 2 == 0 else 0.36
            for s0, s1 in ((0, w), (width - w, width)):
                _pane(p, face, s0, s1, z + 0.03, z + 0.4, SILVER_DRESSED)
            z, k = z + 0.44, k + 1
        _ledge(p, face, -0.05, width + 0.05, 3.25, 0.08, 0.12, SILVER_DRESSED)
        _ledge(p, face, -0.1, width + 0.1, high, 0.25, 0.3, SILVER_DRESSED)
        _shadow(p, face, 0, width, high - 0.6, high - 0.3, 0.25)
    for face, spots in ((lit, (1.5, 4.0)), (side, (1.6, deep - 1.6))):
        for s in spots:
            _silver_square_window(p, face, s, 1.25, 2.7, 1.0, barred=True)
    for face, spots in ((lit, (1.5, 4.0, 6.6)), (side, (1.6, deep - 1.6))):
        for s in spots:
            _silver_square_window(p, face, s, 3.8, 5.3, 1.0)
    _strongroom_door(p, lit, 6.6, 1.5, 2.5)
    rise, inset = 4.4, 2.2
    k = rise / (deep / 2)
    e = 0.35
    end_pitch = rise / inset
    g = e * k / end_pitch
    ze = high - e * k
    run, half, across = wide + 2 * g, deep / 2 + e, deep + 2 * e
    hips = ((0.0, 0.0), (inset + g, half), (run - inset - g, half), (run, 0.0))
    ends = ((0.0, 0.0), (half, inset + g), (across, 0.0))
    front = Slope((u0 - g, v0 - e, ze), (1, 0), (0, 1), k, run, hips)
    back = Slope((u1 + g, v1 + e, ze), (-1, 0), (0, -1), k, run, hips)
    right = Slope((u1 + g, v0 - e, ze), (0, 1), (-1, 0), end_pitch, across, ends)
    _roof_plane(p, f, back, shade(SILVER_SLATE, 0.62), "slate", rng)
    _roof_plane(p, f, front, SILVER_SLATE, "slate", rng)
    _roof_plane(p, f, right, shade(SILVER_SLATE, 0.8), "slate", rng)
    _caps(p, f, front, SILVER_SLATE)
    for a, b in (
        (front.spot(0, 0), front.spot(inset + g, half)),
        (front.spot(run, 0), front.spot(run - inset - g, half)),
    ):
        _bar(p, f.spot(a), f.spot(b), 0.2 * METRE, shade(SILVER_SLATE, 1.15))
    for s in (u0 + 2.6, u1 - 2.6):
        _silver_dormer(p, f, front, s - u0 + g, 1.1, rng)
    _silver_bell_turret(p, f, (u0 + u1) / 2, (v0 + v1) / 2, high + rise)


def _silver_dormer(
    p: Painter, f: Frame, roof: Slope, a: float, b: float, rng: random.Random
) -> None:
    """A little dormer window standing out of a roof's front slope `a` along it and `b` up it,
    plastered white under its own slate gable."""
    u, v, z = roof.spot(a, b)
    lit, _ = _hall(p, f, (u - 0.55, u + 0.55, v - 0.1, v + 1.2), z - 0.2, z + 1.2, SILVER_PLASTER)
    _pane(p, lit, 0.2, 0.9, 0.0 + z, 0.95 + z, SILVER_GLASS)
    _rod(p, lit, (0.55, z), (0.55, z + 0.95), 0.05, SILVER_PLASTER)
    top = (
        f.at(u - 0.7, v - 0.2, z + 1.2),
        f.at(u + 0.7, v - 0.2, z + 1.2),
        f.at(u, v - 0.2, z + 1.9),
    )
    p.polygon(
        [top[0], top[2], f.at(u, v + 1.3, z + 1.9), f.at(u - 0.7, v + 1.3, z + 1.2)], SILVER_SLATE
    )
    p.polygon(
        [top[1], top[2], f.at(u, v + 1.3, z + 1.9), f.at(u + 0.7, v + 1.3, z + 1.2)],
        shade(SILVER_SLATE, 0.75),
    )
    p.polygon([lit.at(0, z + 1.2), lit.at(1.1, z + 1.2), lit.at(0.55, z + 1.85)], SILVER_PLASTER)


def _silver_square_window(
    p: Painter, face: Face, s: float, z0: float, z1: float, wide: float, barred: bool = False
) -> None:
    """A window in a dressed granite surround on a plastered wall, its sashes white, iron bars
    across it if `barred`."""
    _pane(p, face, s - wide / 2 - 0.14, s + wide / 2 + 0.14, z0 - 0.14, z1 + 0.14, SILVER_DRESSED)
    _pane(p, face, s - wide / 2, s + wide / 2, z0, z1, SILVER_GLASS)
    p.polygon(
        [
            face.at(s - wide / 2, z1),
            face.at(s + wide * 0.1, z1),
            face.at(s - wide / 2, z0 + (z1 - z0) * 0.3),
        ],
        face.tone(shade(SILVER_GLASS, 1.6)),
    )
    _rod(p, face, (s, z0), (s, z1), 0.06, SILVER_PLASTER)
    _rod(
        p,
        face,
        (s - wide / 2, (z0 + z1) / 2 + 0.1),
        (s + wide / 2, (z0 + z1) / 2 + 0.1),
        0.06,
        SILVER_PLASTER,
    )
    if barred:
        for k in range(5):
            x = s - wide / 2 + wide * (k + 0.5) / 5
            _rod(p, face, (x, z0 - 0.05), (x, z1 + 0.05), 0.05, SILVER_IRON, 0.06)
    _ledge(p, face, s - wide / 2 - 0.18, s + wide / 2 + 0.18, z0 - 0.1, 0.12, 0.12, SILVER_DRESSED)


def _strongroom_door(p: Painter, face: Face, s: float, wide: float, tall: float) -> None:
    """The strongroom's door: a leaf of riveted iron plate in a heavy frame of dressed stone, banded
    and hung on great strap hinges, with a polished silver handwheel."""
    m = METRE
    _pane(p, face, s - wide / 2 - 0.3, s + wide / 2 + 0.3, 0, tall + 0.35, SILVER_DRESSED)
    _pane(
        p,
        face,
        s - wide / 2 - 0.3,
        s + wide / 2 + 0.3,
        tall + 0.1,
        tall + 0.35,
        SILVER_DRESSED,
        o=0.06,
        k=1.06,
    )
    _pane(p, face, s - wide / 2, s + wide / 2, 0, tall, (30, 32, 36))
    _pane(p, face, s - wide / 2 + 0.06, s + wide / 2 - 0.06, 0.05, tall - 0.05, (74, 80, 88))
    for z in (0.45, tall / 2, tall - 0.45):
        _rod(p, face, (s - wide / 2 + 0.06, z), (s + wide / 2 - 0.06, z), 0.14, (54, 58, 64))
        for k in range(5):
            x, y = face.at(s - wide / 2 + 0.2 + (wide - 0.4) * k / 4, z + 0.12)
            p.blob(x - 0.04 * m, y - 0.04 * m, x + 0.04 * m, y + 0.04 * m, (150, 154, 160))
    x, y = face.at(s + 0.1, tall * 0.55)
    q = 0.32 * m
    p.ellipse(x - q, y - q * 1.1, x + q, y + q * 1.1, SILVER_METAL)
    p.ellipse(x - q * 0.6, y - q * 0.66, x + q * 0.6, y + q * 0.66, (74, 80, 88))
    _bar(p, (x - q, y), (x + q, y), 0.06 * m, SILVER_METAL)
    _bar(p, (x, y - q), (x, y + q), 0.06 * m, SILVER_METAL)
    _glint(p, x - q * 0.6, y - q * 0.6, 0.25 * m)


def _silver_fumes(
    p: Painter, x: float, y: float, size: float, colour: RGB = SILVER_SMOKE, puffs: int = 4
) -> None:
    """Fumes rising from (x, y) on the screen and drifting off to the right in soft, thinning
    wisps, `size` metres across at their start."""
    m = METRE
    blobs = []
    for k in range(puffs):
        r = size * (0.55 + 0.3 * k) * m
        cx, cy = x + size * (0.1 + 0.55 * k) * m, y - size * (0.6 + 1.1 * k) * m
        blobs.append((cx - r, cy - r * 0.75, cx + r, cy + r * 0.75))
    p.soft(blobs, colour, 0.62, 0.35 * size * m)
    p.soft(blobs[:2], shade(colour, 1.08), 0.5, 0.2 * size * m)


def _silver_turret(p: Painter, f: Frame, cu: float, cv: float, high: float) -> None:
    """A square corner turret of the tower's parapet `high` up, corbelled out, with a slit
    window and a low slate pyramid with a silver spike."""
    q = 0.75
    lit, side = _hall(
        p, f, (cu - q, cu + q, cv - q, cv + q), high - 1.8, high + 2.0, SILVER_DRESSED, None
    )
    for face in (lit, side):
        _rod(p, face, (0, high - 0.6), (2 * q, high - 0.6), 0.08, shade(SILVER_DRESSED, 0.7))
        _pane(p, face, q - 0.12, q + 0.12, high + 0.4, high + 1.4, SILVER_DARK)
        _ledge(p, face, -0.1, 2 * q + 0.1, high + 2.0, 0.1, 0.16, SILVER_DRESSED)
    tip = f.at(cu, cv, high + 3.4)
    a = f.at(cu - q - 0.1, cv - q - 0.1, high + 2.0)
    b = f.at(cu + q + 0.1, cv - q - 0.1, high + 2.0)
    c = f.at(cu + q + 0.1, cv + q + 0.1, high + 2.0)
    p.polygon([a, b, tip], SILVER_SLATE)
    p.polygon([b, c, tip], shade(SILVER_SLATE, 0.72))
    _bar(p, tip, (tip[0], tip[1] - 0.8 * METRE), 0.09 * METRE, SILVER_METAL)


def _silver_tarn(
    p: Painter, f: Frame, u: float, v: float, ru: float, rv: float, rng: random.Random
) -> None:
    """A little tarn the slimes settle in, its still water shining silver with the sky over a
    pale margin of grey slime, a dark rim of reflected bank along its far shore."""
    m = METRE
    ts = np.linspace(0, 2 * math.pi, 40, endpoint=False)

    def ring(k: float, z: float = 0.0) -> list[Point]:
        out = []
        for t in ts:
            rho = k * (1 + 0.1 * math.sin(3 * t + 1.0) + 0.06 * math.sin(5 * t + 2.0))
            out.append(f.at(u + ru * rho * math.cos(t), v + rv * rho * math.sin(t), z))
        return out

    x, y = f.at(u, v)
    p.soft(
        [
            (
                x - (ru + rv) * 0.95 * m,
                y - (ru + rv) * 0.32 * m,
                x + (ru + rv) * 0.95 * m,
                y + (ru + rv) * 0.32 * m,
            )
        ],
        SILVER_SLIME,
        0.55,
        0.8 * m,
    )
    p.polygon(ring(1.0), SILVER_SLIME)
    p.polygon(ring(0.84), shade(SILVER_TARN, 0.8))
    p.polygon(ring(0.78), SILVER_TARN)
    far = [q for q, t in zip(ring(0.78), ts, strict=True) if math.sin(t) - math.cos(t) > 0.5]
    if len(far) > 2:
        p.polygon(far, shade(SILVER_TARN, 0.72))
    for _ in range(4):
        uu = u + ru * rng.uniform(-0.45, 0.35)
        vv = v + rv * rng.uniform(-0.5, 0.2)
        a, b = f.at(uu, vv), f.at(uu + rng.uniform(0.8, 1.8), vv)
        _bar(p, a, b, 0.09 * m, shade(SILVER_TARN, 1.32))
    gx, gy = f.at(u - ru * 0.2, v - rv * 0.25)
    _glint(p, gx, gy, 0.5 * m)
    gx, gy = f.at(u + ru * 0.25, v - rv * 0.45)
    _glint(p, gx, gy, 0.32 * m)


def _silver_chrome(
    p: Painter,
    f: Frame,
    foot: tuple[float, float, float],
    profile: list[tuple[float, float]],
    colour: RGB = SILVER_METAL,
    sectors: int = 24,
) -> None:
    """An upright round thing of polished silver standing on `foot` (u, v, z), `profile` giving
    its radius at each height from the foot up: each facet as bright as the sky or as dark as the
    ground it mirrors, with a hard highlight where the sun strikes it."""
    u, v, z = foot
    ts = np.linspace(0, 2 * math.pi, sectors + 1)
    for (h0, r0), (h1, r1) in pairwise(profile):
        long = math.hypot(h1 - h0, r0 - r1) or 1.0
        nh, nz = (h1 - h0) / long, (r0 - r1) / long
        facets = []
        for a, b in pairwise(ts):
            t = (a + b) / 2
            if nh * (math.cos(t) - math.sin(t)) + nz <= 0.0:
                continue
            up = max(-1.0, min(1.0, nz))
            sky = 0.74 + 0.3 * up
            side = -0.2 * math.sin(t) * nh
            spec = 0.55 * math.exp(-(((t - 4.33) / 0.32) ** 2)) * (0.6 + 0.6 * up)
            horizon = -0.3 * math.exp(-(((t - 0.35) / 0.5) ** 2)) * (1 - abs(up))
            tone = sky + side + spec + horizon
            quad = [
                f.at(u + r0 * math.cos(a), v + r0 * math.sin(a), z + h0),
                f.at(u + r0 * math.cos(b), v + r0 * math.sin(b), z + h0),
                f.at(u + r1 * math.cos(b), v + r1 * math.sin(b), z + h1),
                f.at(u + r1 * math.cos(a), v + r1 * math.sin(a), z + h1),
            ]
            facets.append((math.cos(t) - math.sin(t), quad, shade(colour, tone)))
        for _, quad, tone in sorted(facets, key=lambda facet: facet[0]):
            p.polygon(quad, tone)


def _silver_snag(p: Painter, f: Frame, u: float, v: float, z: float, high: float) -> None:
    """A tree killed by the smelter's fumes standing on (u, v, z): a bare grey trunk `high`
    metres tall with a few dead limbs."""
    m = METRE
    wood = (120, 114, 106)
    x, y = f.at(u, v, z)
    _bar(p, (x, y), (x + 0.1 * m, y - high * m), 0.3 * m, wood)
    _bar(p, (x + 0.06 * m, y), (x + 0.12 * m, y - high * m), 0.1 * m, shade(wood, 0.75))
    for up, side, reach in ((0.45, -1, 1.6), (0.62, 1, 1.4), (0.8, -1, 1.0), (0.9, 1, 0.7)):
        bx, by = x + 0.05 * m, y - high * up * m
        tip = (bx + side * reach * m, by - reach * 0.7 * m)
        _bar(p, (bx, by), tip, 0.14 * m, shade(wood, 1.0 if side < 0 else 0.8))
        _bar(p, tip, (tip[0] + side * 0.4 * m, tip[1] - 0.5 * m), 0.08 * m, wood)


def _silver_props(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """A stack of pit props by the shaft: peeled round timbers 3 m long laid along v in rows,
    their cut ends pale towards the light."""
    m = METRE
    wood = (168, 130, 88)
    for row, count in enumerate((5, 4, 3)):
        z = 0.22 + row * 0.38
        for k in reversed(range(count)):
            uu = u + (k - (count - 1) / 2) * 0.44
            a, b = f.at(uu, v + 1.5, z), f.at(uu, v - 1.5, z)
            _bar(p, a, b, 0.42 * m, shade(wood, rng.choice((0.86, 0.92, 1.0))))
            _bar(p, (a[0], a[1] - 0.12 * m), (b[0], b[1] - 0.12 * m), 0.1 * m, shade(wood, 1.15))
            q = 0.21 * m
            p.ellipse(b[0] - q * 0.9, b[1] - q, b[0] + q * 0.9, b[1] + q, (214, 184, 140))


def _silver_miner(p: Painter, f: Frame, u: float, v: float, lamp: bool = True) -> None:
    """A miner 1.75 m tall in the black habit of his guild and its leather apron, a white
    collar and a lamp glowing at his belt."""
    m = METRE
    x, y = f.at(u, v)
    black = (34, 34, 40)
    p.blob(x - 0.35 * m, y - 0.12 * m, x + 0.45 * m, y + 0.16 * m, (40, 40, 40), 90)
    _bar(p, (x - 0.1 * m, y), (x - 0.09 * m, y - 0.85 * m), 0.16 * m, black)
    _bar(p, (x + 0.1 * m, y), (x + 0.09 * m, y - 0.85 * m), 0.16 * m, shade(black, 0.8))
    p.polygon(
        [
            (x - 0.27 * m, y - 0.72 * m),
            (x + 0.27 * m, y - 0.72 * m),
            (x + 0.22 * m, y - 1.5 * m),
            (x - 0.22 * m, y - 1.5 * m),
        ],
        black,
    )
    p.polygon(
        [
            (x - 0.22 * m, y - 0.6 * m),
            (x + 0.05 * m, y - 0.6 * m),
            (x + 0.05 * m, y - 1.0 * m),
            (x - 0.24 * m, y - 1.0 * m),
        ],
        (96, 70, 48),
    )
    _bar(p, (x - 0.2 * m, y - 1.48 * m), (x + 0.2 * m, y - 1.48 * m), 0.1 * m, (230, 228, 220))
    p.blob(x - 0.12 * m, y - 1.78 * m, x + 0.12 * m, y - 1.5 * m, (214, 176, 146))
    p.polygon(
        [
            (x - 0.15 * m, y - 1.72 * m),
            (x + 0.15 * m, y - 1.72 * m),
            (x + 0.1 * m, y - 2.02 * m),
            (x - 0.1 * m, y - 2.02 * m),
        ],
        black,
    )
    if lamp:
        p.blob(x + 0.16 * m, y - 1.0 * m, x + 0.36 * m, y - 0.78 * m, SILVER_HEAT)


def _ashlar_courses(
    p: Painter,
    wall: Wall,
    z0: float,
    z1: float,
    stone: RGB,
    rng: random.Random,
    course: float = 0.5,
) -> None:
    """Coursed stone over a wall from `z0` up to `z1`: blocks a shade lighter or darker than the
    rest, and the mortar line under every course."""
    face = wall.face
    z = z0
    row = 0
    while z + course <= z1 + 1e-6:
        lo, hi = wall.extent(z + course)
        s = lo - (0.5 if row % 2 else 0.0)
        while s < hi:
            long = rng.uniform(0.8, 1.3)
            a, b = max(s, lo) + 0.03, min(s + long, hi) - 0.03
            if b - a > 0.1 and rng.random() < 0.55:
                tint = shade(stone, rng.choice((0.9, 0.94, 1.05, 1.09)))
                _pane(p, face, a, b, z + 0.03, z + course - 0.03, tint)
            s += long
        if hi - lo > 0.1:
            _rod(p, face, (lo, z + course), (hi, z + course), 0.035, shade(stone, 0.78))
        z += course
        row += 1


def _silver_ore_bin(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """A boarded ore bin at the end of the tub road where the galena is tipped for the
    dressing floors: a box of planks between corner posts, heaped with blue-grey ore."""
    wood = (126, 98, 70)
    lit, side = _hall(p, f, (u - 1.3, u + 1.3, v - 1.1, v + 1.1), 0, 1.4, wood, None)
    for face, width in ((lit, 2.6), (side, 2.2)):
        for z in (0.35, 0.7, 1.05):
            _rod(p, face, (0, z), (width, z), 0.04, shade(wood, 0.66))
        for s in (0.08, width - 0.08):
            _rod(p, face, (s, 0), (s, 1.55), 0.16, shade(wood, 0.8))
    _gas_heap(p, f, u, v, 1.2, 1.0, 0.8, SILVER_GALENA, rng, (196, 204, 220), 1.3)


def silver_mine() -> Sprite:
    """A silver mine of the nineteenth century in granite and slate: the Malakow tower over its
    shaft with silvered sheaves on its battlements and the winding engine house behind it, the
    smelting house glowing between its piers, its long flue climbing the barren spur behind to a
    tall square stack, heaps of blue-grey galena with tubs coming out of the tower to the ore
    bin, round buddles and a tarn of grey slime shining silver, and the white mine house under a
    silvered bell cupola, a trolley of polished silver bars before its strongroom door under
    guard."""
    rng = random.Random(47)
    p = Painter(56, 76, (28, 46))
    f = Frame(0, 0)
    m = METRE
    yard = [(-6, 1, 15, 13), (2, -6, 12, 9), (-10, -10, 8, 6), (7, 0, 8, 8)]
    blobs = []
    for u, v, half_u, half_v in yard:
        x, y = f.at(u, v)
        blobs.append((x - half_u * m, y - half_v * m / 2, x + half_u * m, y + half_v * m / 2))
    p.soft(blobs, SILVER_YARD, 0.9, 1.2 * m)
    dust = []
    for u, v, r in ((-11, -9, 4), (-3, 0, 3.5), (2.5, 0.5, 3)):
        x, y = f.at(u, v)
        dust.append((x - r * m, y - r * m / 2, x + r * m, y + r * m / 2))
    p.soft(dust, SILVER_DUST, 0.45, 0.8 * m)
    hu, hv, *_ = SILVER_HILL
    _land(p, (-22, 8, 4, 38), _silver_hill, _silver_hill_paint, 0.3)
    for su, sv, tall in ((-0.9, 24.0, 5.0), (-8.0, 26.0, 4.5), (1.9, 20.5, 4.0)):
        _silver_snag(p, f, su, sv, _silver_hill(su, sv) - 0.2, tall)
    crest = _silver_hill(hu, hv)
    _silver_square_stack(p, f, hu, hv, crest - 0.3, 30, 2.4, 1.6, SILVER_GRANITE, rng)
    for start, end in (
        ((-4.3, 15.5), (-4.3, hv - 1.5)),
        ((1.9, 16.0), (-5.1, 16.0)),
        ((1.5, 11.1), (1.5, 16.8)),
    ):
        _silver_flue(p, f, start, end, rng)
    engine = (-13.0, -8.0, 4.0, 12.5)
    rope_to = _silver_engine_house(p, f, engine, 7.0, rng)
    _silver_smelter(p, f, (-4.5, 5.5, 5.0, 11.0), 5.0, rng)
    tower = (-14.5, -7.0, -3.5, 4.0)
    high = 15.0
    um, vm, deck = _silver_tower(p, f, tower, high, rng)
    _silver_headframe(p, f, um, vm, deck, rope_to)
    _silver_battlements(p, f, tower, high)
    _silver_track(p, f, (-6.9, 0.25), (0.6, 0.25))
    for tu in (-4.6, -2.4):
        _tub(p, tu, 0.25, SILVER_GALENA, glint=SILVER_SHINE if tu < -3 else None)
    _silver_tarn(p, f, 11.5, 0.5, 3.4, 3.0, rng)
    _silver_launder(p, f, [(2.6, 1.4, 1.5), (5.4, 2.6, 1.3), (7.8, -1.8, 1.0), (10.0, -1.2, 0.6)])
    _silver_buddle(p, f, 5.4, 2.6, 2.2)
    _silver_ore_bin(p, f, 2.0, 0.3, rng)
    _silver_buddle(p, f, 7.8, -1.8, 2.2)
    _silver_miner(p, f, 3.9, -1.4)
    _silver_track(p, f, (-10.75, -3.6), (-10.75, -14.0))
    _silver_props(p, f, -14.6, -6.0, rng)
    _gas_heap(p, f, -15.0, -9.5, 2.8, 2.4, 2.2, SILVER_GALENA, rng, (196, 204, 220))
    for k, tv in enumerate((-6.0, -8.4, -10.8)):
        _tub(p, -10.75, tv, SILVER_GALENA, along_u=False, glint=SILVER_SHINE if k != 1 else None)
    _gas_heap(p, f, -6.0, -12.5, 2.2, 2.0, 1.6, shade(SILVER_GALENA, 1.08), rng, (196, 204, 220))
    _silver_miner(p, f, -8.6, -6.8)
    _silver_miner(p, f, -3.0, -4.6, lamp=False)
    _silver_mine_house(p, f, (-0.5, 8.0, -12.0, -6.0), rng)
    _silver_track(p, f, (0.5, -14.9), (9.5, -14.9))
    _silver_trolley(p, f, 5.0, -14.9, rng)
    _vault_guard(p, f, 8.6, -13.9)
    return p.sprite()


MINT_STONE: RGB = (226, 220, 204)
MINT_RUSTIC: RGB = (212, 204, 186)
MINT_DRESSING: RGB = (242, 238, 226)
MINT_PLINTH: RGB = (166, 160, 148)
MINT_LEAD: RGB = (122, 130, 140)
MINT_SLATE: RGB = (84, 92, 108)
MINT_VERDIGRIS: RGB = (98, 164, 140)
MINT_GOLD: RGB = (240, 196, 74)
MINT_SILVER: RGB = (224, 230, 238)
MINT_GLASS: RGB = (50, 60, 78)
MINT_IRON: RGB = (38, 40, 46)
MINT_BRONZE: RGB = (118, 84, 50)
MINT_ASHLAR: RGB = (204, 196, 176)
MINT_PAVING: RGB = (200, 194, 180)
MINT_SETTS: RGB = (130, 126, 118)
MINT_VAN: RGB = (36, 66, 54)
MINT_SMOKE: RGB = (220, 220, 222)
MINT_FIRE: RGB = (252, 160, 70)

# The mint's palace on the ground (u0, u1, v0, v1), its height to the top of its cornice, and the
# middle of its portico along u.
MINT_PALACE = (-21.0, 5.0, -1.0, 11.0)
MINT_HIGH = 12.4
MINT_AXIS = -8.0


def _mint_arch_window(p: Painter, face: Face, s: float, z0: float, z1: float, wide: float) -> None:
    """A tall round-headed window of the press hall under a limestone arch with a keystone, its
    iron glazing bars light against the dark panes."""
    r = wide / 2
    spring = z1 - r

    def arc(rr: float) -> list[Point]:
        return [
            face.at(s + rr * math.cos(a), spring + rr * math.sin(a))
            for a in np.linspace(0, math.pi, 12)
        ]

    p.polygon(arc(r + 0.3) + arc(r)[::-1], face.tone(MINT_DRESSING))
    _pane(p, face, s - 0.15, s + 0.15, z1 - 0.05, z1 + 0.38, MINT_DRESSING, k=1.05)
    p.polygon([face.at(s + r, z0), *arc(r), face.at(s - r, z0)], face.tone(MINT_GLASS))
    _pane(p, face, s - r, s + r, z0, z0 + 0.8, (120, 86, 60))
    bar = shade(MINT_GLASS, 2.0)
    _rod(p, face, (s, z0), (s, z1 - 0.05), 0.05, bar)
    z = z0 + 0.6
    while z < spring:
        _rod(p, face, (s - r, z), (s + r, z), 0.04, bar)
        z += 0.6
    _ledge(p, face, s - r - 0.15, s + r + 0.15, z0, 0.15, 0.15, MINT_DRESSING)


def _mint_roof(
    p: Painter, f: Frame, ground: tuple[float, float, float, float], rng: random.Random
) -> None:
    """What stands on the palace's flat leaded roof behind its balustrade: the rolls of its lead
    sheets, a glazed lantern lighting the hall under it and pairs of limestone chimney stacks
    with clay pots towards its ends."""
    m = METRE
    u0, u1, v0, v1 = ground
    z = MINT_HIGH
    u = u0 + 0.8
    while u < u1 - 0.5:
        _bar(p, f.at(u, v0 + 0.6, z), f.at(u, v1 - 0.6, z), 0.06 * m, shade(MINT_LEAD, 1.2))
        u += 0.8
    lu, lv = u1 - 6.5, (v0 + v1) / 2 + 0.5
    lit, side = _hall(p, f, (lu - 2.0, lu + 2.0, lv - 3.0, lv + 3.0), z, z + 0.6, MINT_DRESSING)
    glass = shade(MINT_GLASS, 1.6)
    left, right = (lu - 2.0, lv - 3.0), (lu + 2.0, lv + 3.0)
    ridge = z + 2.0
    p.polygon(
        [
            f.at(left[0], left[1], z + 0.6),
            f.at(right[0], left[1], z + 0.6),
            f.at(lu + 0.6, lv - 1.4, ridge),
            f.at(lu - 0.6, lv - 1.4, ridge),
        ],
        glass,
    )
    p.polygon(
        [
            f.at(right[0], left[1], z + 0.6),
            f.at(right[0], right[1], z + 0.6),
            f.at(lu + 0.6, lv + 1.4, ridge),
            f.at(lu + 0.6, lv - 1.4, ridge),
        ],
        shade(glass, 0.72),
    )
    for k in range(1, 8):
        t = k / 8
        a = f.at(left[0] + 4.0 * t, left[1], z + 0.6)
        b = f.at(lu - 0.6 + 1.2 * t, lv - 1.4, ridge)
        _bar(p, a, b, 0.05 * m, MINT_IRON)
    for k in range(1, 6):
        t = k / 6
        a = f.at(right[0], left[1] + 6.0 * t, z + 0.6)
        b = f.at(lu + 0.6, lv - 1.4 + 2.8 * t, ridge)
        _bar(p, a, b, 0.05 * m, MINT_IRON)
    _bar(p, f.at(lu - 0.6, lv - 1.4, ridge), f.at(lu + 0.6, lv - 1.4, ridge), 0.1 * m, MINT_IRON)
    _bar(p, f.at(lu + 0.6, lv - 1.4, ridge), f.at(lu + 0.6, lv + 1.4, ridge), 0.1 * m, MINT_IRON)
    for su in (u0 + 2.2, u1 - 1.8):
        for sv in (v1 - 2.0, v0 + 2.4):
            q = (0.6, 1.1)
            lit, side = _hall(
                p, f, (su - q[0], su + q[0], sv - q[1], sv + q[1]), z, z + 2.4, MINT_STONE
            )
            for face, width in ((lit, 2 * q[0]), (side, 2 * q[1])):
                _ledge(p, face, -0.1, width + 0.1, z + 2.2, 0.12, 0.2, MINT_DRESSING)
            for k in range(3):
                pv = sv - 0.7 + 0.7 * k
                _hall(
                    p,
                    f,
                    (su - 0.16, su + 0.16, pv - 0.16, pv + 0.16),
                    z + 2.4,
                    z + 2.85,
                    (176, 96, 64),
                    (52, 40, 36),
                )


def _mint_strongboxes(p: Painter, f: Frame, u: float, v: float) -> None:
    """Strongboxes waiting by the strongroom door to be loaded: chests of dark oak bound and
    cornered in iron, stacked two high, a canvas bag of new coin slumped against them and a few
    gold pieces spilt from its mouth, glinting."""
    m = METRE
    oak = (92, 64, 44)
    for du, dv, z in ((0.0, 0.6, 0.0), (0.0, -0.4, 0.0), (0.05, 0.1, 0.62)):
        lit, side = _hall(
            p,
            f,
            (u + du - 0.42, u + du + 0.42, v + dv - 0.48, v + dv + 0.48),
            z,
            z + 0.6,
            oak,
            shade(oak, 1.15),
        )
        for face, width in ((lit, 0.84), (side, 0.96)):
            for s in (0.06, width - 0.06):
                _rod(p, face, (s, z), (s, z + 0.6), 0.08, MINT_IRON)
            _rod(p, face, (0, z + 0.3), (width, z + 0.3), 0.06, MINT_IRON)
        x, y = lit.at(0.42, z + 0.38)
        p.blob(x - 0.06 * m, y - 0.06 * m, x + 0.06 * m, y + 0.06 * m, MINT_GOLD)
    x, y = f.at(u + 0.75, v - 0.9)
    sack = (196, 178, 140)
    p.blob(x - 0.42 * m, y - 0.9 * m, x + 0.42 * m, y + 0.12 * m, sack)
    p.blob(x - 0.36 * m, y - 0.82 * m, x + 0.02 * m, y - 0.1 * m, shade(sack, 1.1))
    _bar(p, (x - 0.15 * m, y - 0.85 * m), (x + 0.15 * m, y - 0.85 * m), 0.1 * m, (120, 90, 60))
    for dx, dy in ((0.5, 0.05), (0.75, 0.2), (0.62, -0.05), (0.95, 0.1)):
        cx, cy = x + dx * m, y + dy * m
        q = 0.11 * m
        p.ellipse(cx - q, cy - q * 0.55, cx + q, cy + q * 0.55, MINT_GOLD)
    _glint(p, x + 0.7 * m, y - 0.05 * m, 0.3 * m)


def _mint_porter(p: Painter, f: Frame, u: float, v: float) -> None:
    """A porter of the mint in a grey coat and cap carrying a small iron-bound strongbox in his
    arms to the van."""
    m = METRE
    x, y = f.at(u, v)
    coat = (98, 100, 106)
    p.blob(x - 0.35 * m, y - 0.12 * m, x + 0.45 * m, y + 0.16 * m, (40, 40, 40), 90)
    _bar(p, (x - 0.14 * m, y), (x - 0.08 * m, y - 0.85 * m), 0.16 * m, (44, 44, 48))
    _bar(p, (x + 0.16 * m, y), (x + 0.1 * m, y - 0.85 * m), 0.16 * m, (38, 38, 42))
    p.polygon(
        [
            (x - 0.27 * m, y - 0.75 * m),
            (x + 0.27 * m, y - 0.75 * m),
            (x + 0.23 * m, y - 1.5 * m),
            (x - 0.23 * m, y - 1.5 * m),
        ],
        coat,
    )
    p.blob(x - 0.12 * m, y - 1.8 * m, x + 0.12 * m, y - 1.52 * m, (214, 176, 146))
    p.polygon(
        [
            (x - 0.15 * m, y - 1.74 * m),
            (x + 0.15 * m, y - 1.74 * m),
            (x + 0.13 * m, y - 1.9 * m),
            (x - 0.13 * m, y - 1.9 * m),
        ],
        shade(coat, 0.7),
    )
    _bar(p, (x - 0.22 * m, y - 1.82 * m), (x + 0.04 * m, y - 1.8 * m), 0.05 * m, (30, 30, 34))
    p.polygon(
        [
            (x - 0.3 * m, y - 1.0 * m),
            (x + 0.32 * m, y - 1.0 * m),
            (x + 0.32 * m, y - 1.38 * m),
            (x - 0.3 * m, y - 1.38 * m),
        ],
        (92, 64, 44),
    )
    for dx in (-0.24, 0.24):
        _bar(p, (x + dx * m, y - 1.0 * m), (x + dx * m, y - 1.38 * m), 0.06 * m, MINT_IRON)
    _bar(p, (x - 0.32 * m, y - 1.2 * m), (x + 0.34 * m, y - 1.2 * m), 0.08 * m, coat)


def _mint_setts(p: Painter, f: Frame, ground: tuple[float, float, float, float]) -> None:
    """The yard paved in granite setts laid in rows across it, a gutter of flat stones down its
    middle."""
    m = METRE
    u0, u1, v0, v1 = ground
    p.polygon([f.at(u0, v0), f.at(u1, v0), f.at(u1, v1), f.at(u0, v1)], MINT_SETTS)
    v = v0 + 0.35
    row = 0
    while v < v1:
        _bar(p, f.at(u0, v), f.at(u1, v), 0.04 * m, shade(MINT_SETTS, 0.8))
        u = u0 + (0.3 if row % 2 else 0.0)
        while u < u1:
            _bar(p, f.at(u, v - 0.35), f.at(u, v), 0.03 * m, shade(MINT_SETTS, 0.84))
            u += 0.6
        v += 0.35
        row += 1
    um = (u0 + u1) / 2 + 1.0
    p.polygon(
        [f.at(um - 0.3, v0), f.at(um + 0.3, v0), f.at(um + 0.3, v1), f.at(um - 0.3, v1)],
        shade(MINT_SETTS, 1.12),
    )


def _mint_rustication(
    p: Painter, face: Face, width: float, z0: float, z1: float, rng: random.Random
) -> None:
    """Block rustication over a wall from `z0` up to `z1`: deep channelled joints between
    courses of stone 0.55 m high, the upright joints staggered, each block a touch its own
    shade, the sun catching the lower lip of every channel."""
    z = z0
    row = 0
    while z + 0.55 <= z1 + 1e-6:
        s = -0.6 if row % 2 else 0.0
        while s < width:
            a, b = max(s, 0.0), min(s + 1.2, width)
            if rng.random() < 0.5 and b - a > 0.2:
                _pane(
                    p,
                    face,
                    a + 0.04,
                    b - 0.04,
                    z + 0.06,
                    z + 0.5,
                    MINT_RUSTIC,
                    k=rng.choice((0.95, 1.04)),
                )
            if s > 0:
                _rod(p, face, (s, z + 0.04), (s, z + 0.51), 0.07, shade(MINT_RUSTIC, 0.62))
            s += 1.2
        _rod(p, face, (0, z + 0.55), (width, z + 0.55), 0.09, shade(MINT_RUSTIC, 0.6))
        _rod(p, face, (0, z + 0.49), (width, z + 0.49), 0.04, shade(MINT_RUSTIC, 1.08))
        z += 0.55
        row += 1


def _mint_barred_window(
    p: Painter, face: Face, s: float, z0: float, z1: float, wide: float
) -> None:
    """A round-headed window of the rusticated ground floor, `wide` across about `s` from its
    sill `z0` to its crown `z1`, under radiating voussoirs and a keystone, a grille of iron bars
    set across it."""
    r = wide / 2
    spring = z1 - r

    def arc(rr: float, steps: int = 12) -> list[Point]:
        return [
            face.at(s + rr * math.cos(a), spring + rr * math.sin(a))
            for a in np.linspace(0, math.pi, steps)
        ]

    p.polygon(
        [face.at(s + r + 0.45, spring), *arc(r + 0.45), face.at(s - r - 0.45, spring)],
        face.tone(MINT_DRESSING, 0.96),
    )
    for a in np.linspace(0.2, math.pi - 0.2, 6):
        _rod(
            p,
            face,
            (s + r * math.cos(a), spring + r * math.sin(a)),
            (s + (r + 0.45) * math.cos(a), spring + (r + 0.45) * math.sin(a)),
            0.05,
            shade(MINT_DRESSING, 0.7),
        )
    _pane(p, face, s - 0.16, s + 0.16, z1 - 0.05, z1 + 0.5, MINT_DRESSING, o=0.04, k=1.05)
    p.polygon([face.at(s + r, z0), *arc(r), face.at(s - r, z0)], face.tone(shade(MINT_STONE, 0.5)))
    inner = r - 0.1
    p.polygon([face.at(s + inner, z0), *arc(inner), face.at(s - inner, z0)], face.tone(MINT_GLASS))
    p.polygon(
        [face.at(s - inner, spring), face.at(s, z1 - 0.12), face.at(s - inner, z0 + 0.8)],
        face.tone(shade(MINT_GLASS, 1.55)),
    )
    for k in range(5):
        x = s - r + wide * (k + 0.5) / 5
        top = spring + math.sqrt(max(0.0, r * r - (x - s) ** 2))
        _rod(p, face, (x, z0 - 0.05), (x, top), 0.07, MINT_IRON, 0.08)
    for z in (z0 + (spring - z0) * 0.35, spring):
        _rod(p, face, (s - r, z), (s + r, z), 0.07, MINT_IRON, 0.08)
    _ledge(p, face, s - r - 0.2, s + r + 0.2, z0, 0.16, 0.2, MINT_DRESSING)


def _mint_tall_window(
    p: Painter, face: Face, s: float, z0: float, z1: float, wide: float, head: str
) -> None:
    """A tall sash window of the piano nobile, `wide` across about `s` from `z0` to `z1`, in a
    moulded surround on a balustered apron, under a pediment or a cornice on consoles."""
    _pane(p, face, s - wide / 2 - 0.22, s + wide / 2 + 0.22, z0 - 0.05, z1 + 0.22, MINT_DRESSING)
    _pane(p, face, s - wide / 2, s + wide / 2, z0, z1, shade(MINT_STONE, 0.5))
    _pane(p, face, s - wide / 2 + 0.08, s + wide / 2, z0, z1 - 0.06, MINT_DRESSING)
    _pane(p, face, s - wide / 2 + 0.16, s + wide / 2 - 0.08, z0 + 0.08, z1 - 0.14, MINT_GLASS)
    p.polygon(
        [
            face.at(s - wide / 2 + 0.16, z1 - 0.14),
            face.at(s + 0.1, z1 - 0.14),
            face.at(s - wide / 2 + 0.16, z0 + (z1 - z0) * 0.4),
        ],
        face.tone(shade(MINT_GLASS, 1.6)),
    )
    for z in (z0 + (z1 - z0) * 0.5, z0 + (z1 - z0) * 0.75):
        _rod(p, face, (s - wide / 2 + 0.1, z), (s + wide / 2 - 0.05, z), 0.06, MINT_DRESSING)
    _rod(p, face, (s, z0 + 0.05), (s, z1 - 0.1), 0.05, MINT_DRESSING)
    _pane(
        p, face, s - wide / 2 - 0.1, s + wide / 2 + 0.1, z0 - 0.75, z0 - 0.12, MINT_DRESSING, k=0.94
    )
    for k in range(4):
        x = s - wide / 2 + wide * (k + 0.5) / 4
        _rod(p, face, (x, z0 - 0.7), (x, z0 - 0.16), 0.1, shade(MINT_DRESSING, 0.84), 0.04)
    _ledge(p, face, s - wide / 2 - 0.3, s + wide / 2 + 0.3, z0, 0.18, 0.12, MINT_DRESSING)
    top = z1 + 0.22
    if head == "pediment":
        _ledge(
            p, face, s - wide / 2 - 0.35, s + wide / 2 + 0.35, top + 0.14, 0.16, 0.14, MINT_DRESSING
        )
        p.polygon(
            [
                face.at(s - wide / 2 - 0.35, top + 0.14, 0.1),
                face.at(s + wide / 2 + 0.35, top + 0.14, 0.1),
                face.at(s, top + 0.85, 0.1),
            ],
            face.tone(MINT_DRESSING),
        )
        p.polygon(
            [
                face.at(s - wide / 2, top + 0.24, 0.1),
                face.at(s + wide / 2, top + 0.24, 0.1),
                face.at(s, top + 0.66, 0.1),
            ],
            face.tone(MINT_DRESSING, 0.86),
        )
    else:
        _ledge(p, face, s - wide / 2 - 0.3, s + wide / 2 + 0.3, top + 0.3, 0.2, 0.16, MINT_DRESSING)
        for x in (s - wide / 2 - 0.12, s + wide / 2 + 0.12):
            _pane(p, face, x - 0.08, x + 0.08, top - 0.35, top + 0.14, MINT_DRESSING, 0.06, 0.9)


def _mint_balustrade(p: Painter, face: Face, s0: float, s1: float, z: float) -> None:
    """A stone balustrade along the top of a wall from `s0` to `s1`: a plinth, rows of turned
    balusters between pedestals and a coping rail."""
    _pane(p, face, s0, s1, z, z + 0.2, MINT_DRESSING, o=0.05)
    s = s0 + 0.2
    count = 0
    while s < s1 - 0.1:
        if count % 12 == 0:
            _pane(p, face, s - 0.2, s + 0.2, z + 0.2, z + 0.95, MINT_DRESSING, o=0.06, k=1.02)
        else:
            _rod(p, face, (s, z + 0.22), (s, z + 0.9), 0.13, shade(MINT_DRESSING, 0.97), 0.05)
            x, y = face.at(s, z + 0.4, 0.06)
            q = 0.09 * METRE
            p.blob(x - q, y - q, x + q, y + q, face.tone(MINT_DRESSING, 1.04))
        s += 0.3
        count += 1
    _ledge(p, face, s0 - 0.05, s1 + 0.05, z + 1.05, 0.12, 0.15, MINT_DRESSING)


def _mint_cornice(p: Painter, face: Face, width: float, z: float) -> None:
    """The palace's crowning entablature: a plain frieze, a row of modillions and a deep
    projecting cornice casting its shadow down the wall."""
    _pane(p, face, 0, width, z - 1.3, z - 0.6, MINT_DRESSING, k=0.96)
    _ledge(p, face, -0.05, width + 0.05, z - 0.6, 0.12, 0.1, MINT_DRESSING)
    s = 0.25
    while s < width - 0.1:
        _pane(p, face, s - 0.07, s + 0.07, z - 0.48, z - 0.3, MINT_DRESSING, 0.25, 0.86)
        s += 0.45
    _ledge(p, face, -0.3, width + 0.3, z, 0.45, 0.3, MINT_DRESSING)
    _shadow(p, face, 0, width, z - 1.1, z - 0.3, 0.2)


def _mint_coin(p: Painter, face: Face, s: float, z: float, r: float) -> None:
    """The mint's sign set in the tympanum of its pediment: a great coin standing out of the
    wall, a ring of silver with a milled edge round a disc of gold struck with a laureate head in
    profile, glinting in the sun."""
    m = METRE

    def circle(rr: float, o: float, dz: float = 0.0, steps: int = 32) -> list[Point]:
        return [
            face.at(s + rr * math.cos(t), z + dz + rr * math.sin(t), o)
            for t in np.linspace(0, 2 * math.pi, steps, endpoint=False)
        ]

    p.polygon(circle(r + 0.1, 0.0, -0.1), face.tone((70, 64, 58)))
    p.polygon(circle(r, 0.22), face.tone(shade(MINT_SILVER, 0.62)))
    p.polygon(circle(r * 0.96, 0.26), face.tone(shade(MINT_SILVER, 0.84)))
    lit = [
        face.at(s + rr * math.cos(t), z + rr * math.sin(t), 0.27)
        for rr, ts in ((r * 0.96, np.linspace(0.6, 3.9, 16)), (r * 0.74, np.linspace(3.9, 0.6, 16)))
        for t in ts
    ]
    p.polygon(lit, face.tone(shade(MINT_SILVER, 1.06)))
    for k in range(36):
        t = 2 * math.pi * k / 36
        _bar(
            p,
            face.at(s + r * 0.9 * math.cos(t), z + r * 0.9 * math.sin(t), 0.27),
            face.at(s + r * 0.98 * math.cos(t), z + r * 0.98 * math.sin(t), 0.27),
            0.05 * m,
            face.tone(shade(MINT_SILVER, 0.72)),
        )
    p.polygon(circle(r * 0.7, 0.28), face.tone(shade(MINT_GOLD, 0.8)))
    p.polygon(circle(r * 0.66, 0.3), face.tone(MINT_GOLD))
    for k in range(20):
        t = 2 * math.pi * k / 20
        x, y = face.at(s + r * 0.58 * math.cos(t), z + r * 0.58 * math.sin(t), 0.31)
        q = 0.035 * m
        p.blob(x - q, y - q, x + q, y + q, face.tone(shade(MINT_GOLD, 1.18)))
    head = [
        (-0.05, -0.42),
        (0.2, -0.42),
        (0.17, -0.24),
        (0.27, -0.12),
        (0.29, 0.06),
        (0.22, 0.25),
        (0.05, 0.36),
        (-0.12, 0.35),
        (-0.25, 0.24),
        (-0.3, 0.1),
        (-0.37, 0.04),
        (-0.31, -0.02),
        (-0.34, -0.1),
        (-0.26, -0.15),
        (-0.24, -0.28),
        (-0.12, -0.32),
    ]
    shadow = [face.at(s + (x + 0.04) * r, z + (y - 0.04) * r, 0.32) for x, y in head]
    p.polygon(shadow, face.tone(shade(MINT_GOLD, 0.66)))
    p.polygon(
        [face.at(s + x * r, z + y * r, 0.33) for x, y in head], face.tone(shade(MINT_GOLD, 1.12))
    )
    for k in range(5):
        t = 0.5 + k * 0.32
        x, y = face.at(
            s + 0.18 * r * math.cos(t) + 0.02 * r, z + 0.2 * r + 0.18 * r * math.sin(t), 0.34
        )
        q = 0.07 * m
        p.blob(x - q, y - q * 0.6, x + q, y + q * 0.6, face.tone(shade(MINT_GOLD, 0.78)))
    gx, gy = face.at(s - r * 0.55, z + r * 0.55, 0.3)
    _glint(p, gx, gy, 0.45 * m)
    gx, gy = face.at(s + r * 0.35, z - r * 0.2, 0.34)
    _glint(p, gx, gy, 0.3 * m, (255, 244, 200))


def _mint_laurel(p: Painter, face: Face, s0: float, s1: float, z: float, o: float) -> None:
    """A gilt spray of laurel lying along a wall from `s0` to `s1` at `z`, its leaves paired
    along its stem."""
    m = METRE
    _bar(p, face.at(s0, z, o), face.at(s1, z + 0.15, o), 0.05 * m, face.tone(MINT_GOLD, 0.8))
    for k in range(6):
        t = (k + 0.5) / 6
        x, y = face.at(s0 + (s1 - s0) * t, z + 0.15 * t, o)
        for side in (-1, 1):
            q = 0.12 * m
            p.blob(
                x - q,
                y - q * 0.55 + side * 0.1 * m,
                x + q,
                y + q * 0.55 + side * 0.1 * m,
                face.tone(MINT_GOLD, 1.0 if side < 0 else 0.86),
            )


def _mint_column(p: Painter, f: Frame, u: float, v: float, z0: float, z1: float, r: float) -> None:
    """A fluted column of the portico's giant order standing from `z0` to `z1` at (u, v): a
    square plinth, a moulded base, a shaft narrowing as it rises and a capital curling out
    under a square abacus."""
    _hall(
        p,
        f,
        (u - r * 1.25, u + r * 1.25, v - r * 1.25, v + r * 1.25),
        z0,
        z0 + 0.35,
        MINT_DRESSING,
        shade(MINT_DRESSING, 1.04),
    )
    _cylinder(p, f, (u, v, z0 + 0.35), (u, v, z0 + 0.6), r * 1.12, MINT_DRESSING, steps=14)
    top = z1 - 0.9
    _cylinder(p, f, (u, v, z0 + 0.6), (u, v, top), r, MINT_STONE, r1=r * 0.86, steps=14, gloss=0.08)
    for t in np.linspace(-2.2, 0.3, 6):
        a = f.at(u + r * 0.98 * math.cos(t), v + r * 0.98 * math.sin(t), z0 + 0.7)
        b = f.at(u + r * 0.85 * math.cos(t), v + r * 0.85 * math.sin(t), top - 0.1)
        _bar(p, a, b, 0.04 * METRE, shade(MINT_STONE, 0.78 - 0.1 * math.sin(t)))
    _turned3(p, f, (u, v, top), [(0.0, r * 0.88), (0.5, r * 1.1), (0.7, r * 1.25)], MINT_DRESSING)
    q = r * 1.35
    _hall(
        p, f, (u - q, u + q, v - q, v + q), z1 - 0.2, z1, MINT_DRESSING, shade(MINT_DRESSING, 1.05)
    )
    for su in (-1, 1):
        x, y = f.at(u + su * r * 1.0, v - r * 1.0, top + 0.45)
        q = 0.16 * METRE
        p.ellipse(x - q, y - q, x + q, y + q, MINT_DRESSING)


def _mint_shell(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    r: float,
    z: float,
    rise: float,
    colour: RGB,
    ribs: int = 12,
) -> None:
    """A dome `r` round on its drum at (u, v) `z` up, rising `rise` to its crown, each of its
    panels toned by the way it faces the light, with raised ribs running up to its crown."""
    rings, sectors = 9, 36
    for i in range(rings):
        p0, p1 = i / rings * math.pi / 2, (i + 1) / rings * math.pi / 2
        pm = (p0 + p1) / 2
        facets = []
        for j in range(sectors):
            t0, t1 = 2 * math.pi * j / sectors, 2 * math.pi * (j + 1) / sectors
            tm = (t0 + t1) / 2
            n = (
                math.cos(pm) * math.cos(tm) * rise / r,
                math.cos(pm) * math.sin(tm) * rise / r,
                math.sin(pm),
            )
            if n[0] - n[1] + n[2] <= 0:
                continue
            quad = [
                f.at(
                    u + r * math.cos(p0) * math.cos(t0),
                    v + r * math.cos(p0) * math.sin(t0),
                    z + rise * math.sin(p0),
                ),
                f.at(
                    u + r * math.cos(p0) * math.cos(t1),
                    v + r * math.cos(p0) * math.sin(t1),
                    z + rise * math.sin(p0),
                ),
                f.at(
                    u + r * math.cos(p1) * math.cos(t1),
                    v + r * math.cos(p1) * math.sin(t1),
                    z + rise * math.sin(p1),
                ),
                f.at(
                    u + r * math.cos(p1) * math.cos(t0),
                    v + r * math.cos(p1) * math.sin(t0),
                    z + rise * math.sin(p1),
                ),
            ]
            facets.append((math.cos(tm) - math.sin(tm), quad, shade(colour, _tone(n))))
        for _, quad, tone in sorted(facets, key=lambda facet: facet[0]):
            p.polygon(quad, tone)
    for k in range(ribs):
        t = 2 * math.pi * (k + 0.5) / ribs
        if math.cos(t) - math.sin(t) < -0.3:
            continue
        pts = [
            f.at(
                u + r * math.cos(ph) * math.cos(t),
                v + r * math.cos(ph) * math.sin(t),
                z + rise * math.sin(ph),
            )
            for ph in np.linspace(0, math.pi / 2 * 0.86, 10)
        ]
        tone = shade(colour, 1.22 if math.sin(t) < 0 else 0.98)
        for a, b in pairwise(pts):
            _bar(p, a, b, 0.14 * METRE, tone)


def _mint_dome(p: Painter, f: Frame, u: float, v: float, z: float) -> None:
    """The dome over the mint's hall: a square attic, a drum of pale stone ringed by coupled
    pilasters and arched windows, a cornice, a ribbed dome of copper gone green, and a lantern
    crowned with a gilt ball."""
    m = METRE
    q = 4.4
    lit, side = _hall(
        p, f, (u - q, u + q, v - q, v + q), z - 0.6, z + 0.9, MINT_STONE, shade(MINT_LEAD, 1.05)
    )
    for face in (lit, side):
        _ledge(p, face, -0.05, 2 * q + 0.05, z + 0.9, 0.15, 0.18, MINT_DRESSING)
    r = 3.5
    z0, z1 = z + 0.9, z + 4.0
    _gas_drum(p, f, u, v, r, z0, z1, MINT_STONE, steps=36)
    count = 12
    for k in range(count):
        t = 2 * math.pi * k / count
        if math.cos(t) - math.sin(t) < 0.15:
            continue
        light = 0.8 - 0.22 * math.sin(t)
        for dt in (-0.07, 0.07):
            a = f.at(u + (r + 0.05) * math.cos(t + dt), v + (r + 0.05) * math.sin(t + dt), z0)
            b = f.at(u + (r + 0.05) * math.cos(t + dt), v + (r + 0.05) * math.sin(t + dt), z1)
            _bar(p, a, b, 0.16 * m, shade(MINT_DRESSING, light))
        tw = t + math.pi / count
        if math.cos(tw) - math.sin(tw) < 0.2:
            continue
        w = 0.11
        pts = [f.at(u + (r + 0.04) * math.cos(tw - w), v + (r + 0.04) * math.sin(tw - w), z0 + 0.5)]
        for ang in np.linspace(math.pi, 0, 7):
            tt = tw + w * math.cos(ang)
            pts.append(
                f.at(
                    u + (r + 0.04) * math.cos(tt),
                    v + (r + 0.04) * math.sin(tt),
                    z1 - 0.9 + 0.4 * math.sin(ang),
                )
            )
        pts.append(
            f.at(u + (r + 0.04) * math.cos(tw + w), v + (r + 0.04) * math.sin(tw + w), z0 + 0.5)
        )
        p.polygon(pts, shade(MINT_GLASS, light))
    _gas_drum(p, f, u, v, r + 0.3, z1, z1 + 0.35, MINT_DRESSING, steps=36)
    _gas_disc(p, f, u, v, r + 0.3, z1 + 0.35, shade(MINT_DRESSING, 1.02))
    _mint_shell(p, f, u, v, r, z1 + 0.35, 3.6, MINT_VERDIGRIS)
    top = z1 + 0.35 + 3.6 * math.sin(math.pi / 2 * 0.86)
    lr = 0.85
    _gas_drum(p, f, u, v, lr, top - 0.2, top + 1.3, MINT_STONE, steps=16)
    for t in (-2.4, -1.6, -0.8, 0.0):
        a = f.at(u + lr * 1.02 * math.cos(t), v + lr * 1.02 * math.sin(t), top + 0.2)
        b = f.at(u + lr * 1.02 * math.cos(t), v + lr * 1.02 * math.sin(t), top + 1.0)
        _bar(p, a, b, 0.22 * m, shade(MINT_GLASS, 0.9))
    _gas_drum(p, f, u, v, lr + 0.15, top + 1.3, top + 1.5, MINT_DRESSING, steps=16)
    _mint_shell(p, f, u, v, lr + 0.1, top + 1.5, 0.9, MINT_VERDIGRIS, 8)
    x, y = f.at(u, v, top + 2.45)
    _bar(p, (x, y + 0.3 * m), (x, y - 0.9 * m), 0.1 * m, MINT_GOLD)
    q = 0.3 * m
    p.ellipse(x - q, y - q, x + q, y + q, MINT_GOLD)
    _glint(p, x - 0.1 * m, y - 0.1 * m, 0.3 * m, (255, 246, 210))


def _mint_door(p: Painter, face: Face, s: float, wide: float, tall: float) -> None:
    """The mint's great door under its portico: two leaves of bronze panelled and studded with
    gilt, under a fanlight in a moulded round-headed surround."""
    r = wide / 2
    spring = tall - r

    def arc(rr: float) -> list[Point]:
        return [
            face.at(s + rr * math.cos(a), spring + rr * math.sin(a))
            for a in np.linspace(0, math.pi, 12)
        ]

    p.polygon(
        [face.at(s + r + 0.35, 0), *arc(r + 0.35), face.at(s - r - 0.35, 0)],
        face.tone(MINT_DRESSING),
    )
    p.polygon([face.at(s + r, 0), *arc(r), face.at(s - r, 0)], face.tone(shade(MINT_GLASS, 0.8)))
    _pane(p, face, s - r, s + r, 0, spring, MINT_BRONZE)
    _rod(p, face, (s, 0), (s, spring), 0.06, shade(MINT_BRONZE, 0.6))
    for z0, z1 in ((0.3, spring * 0.45), (spring * 0.52, spring - 0.25)):
        for a, b in ((s - r + 0.15, s - 0.12), (s + 0.12, s + r - 0.15)):
            _pane(p, face, a, b, z0, z1, MINT_BRONZE, k=0.82)
            x, y = face.at((a + b) / 2, (z0 + z1) / 2)
            q = 0.07 * METRE
            p.blob(x - q, y - q, x + q, y + q, face.tone(MINT_GOLD))
    for t in np.linspace(0.3, math.pi - 0.3, 5):
        _rod(p, face, (s, spring), (s + r * math.cos(t), spring + r * math.sin(t)), 0.05, MINT_GOLD)
    _rod(p, face, (s - r, spring), (s + r, spring), 0.1, MINT_GOLD)


def _mint_palace(
    p: Painter, f: Frame, ground: tuple[float, float, float, float], rng: random.Random
) -> tuple[Face, Face]:
    """The mint's palace of pale limestone: a plinth, a ground floor in deep block rustication
    with round-headed windows barred in iron, the strongroom's armoured door in its end wall, a
    piano nobile of tall windows under pediments and cornices, quoins up its corners, an attic,
    a deep cornice on modillions and a balustrade round its flat leaded roof; returns its lit
    and end walls."""
    u0, u1, v0, v1 = ground
    long, deep = u1 - u0, v1 - v0
    high = MINT_HIGH
    lit, side = _hall(p, f, ground, 0, high, MINT_STONE, shade(MINT_LEAD, 1.08))
    portico = (MINT_AXIS - u0 - 7.0, MINT_AXIS - u0 + 7.0)
    for face, width in ((lit, long), (side, deep)):
        _pane(p, face, 0, width, 0, 0.9, MINT_PLINTH)
        _ledge(p, face, -0.04, width + 0.04, 0.95, 0.12, 0.12, MINT_DRESSING)
        _mint_rustication(p, face, width, 0.95, 5.35, rng)
        _ledge(p, face, -0.06, width + 0.06, 5.6, 0.22, 0.3, MINT_DRESSING)
        _quoins(p, face, width, 5.6, 10.0, MINT_DRESSING)
        _ledge(p, face, -0.04, width + 0.04, 10.2, 0.12, 0.16, MINT_DRESSING)
        _mint_cornice(p, face, width, high)
    for k, s in enumerate((2.0, 4.6, long - 4.6, long - 2.0)):
        _mint_barred_window(p, lit, s, 1.5, 4.6, 1.2)
        _mint_tall_window(p, lit, s, 6.6, 9.3, 1.2, "pediment" if k % 2 else "cornice")
        _pane(p, lit, s - 0.5, s + 0.5, 10.5, 11.1, MINT_GLASS)
        _pane(p, lit, s - 0.6, s + 0.6, 10.4, 10.48, MINT_DRESSING)
    for s in (portico[0] + 2.3, portico[0] + 4.6, portico[1] - 4.6, portico[1] - 2.3):
        _mint_tall_window(p, lit, s, 6.6, 9.3, 1.1, "cornice")
    axes = (2.8, 6.1, 9.4)
    for k, s in enumerate(axes):
        if k:
            _mint_barred_window(p, side, s, 1.5, 4.6, 1.2)
        _mint_tall_window(p, side, s, 6.6, 9.3, 1.2, "cornice" if k == 1 else "pediment")
        _pane(p, side, s - 0.5, s + 0.5, 10.5, 11.1, MINT_GLASS)
    _strongroom_door(p, side, axes[0], 2.2, 3.4)
    _mint_roof(p, f, ground, rng)
    for face, width in ((lit, long), (side, deep)):
        _mint_balustrade(p, face, 0, width, high)
    return lit, side


def _mint_portico(p: Painter, f: Frame, facade: Face, rng: random.Random) -> None:
    """The portico before the palace's front: a podium up a flight of steps, six fluted columns
    of the giant order, an entablature and a pediment over them bearing the great coin between
    sprays of gilt laurel, gilt acroteria on its corners, and in the shadow behind the columns
    the great bronze door."""
    m = METRE
    v_wall = facade.v
    u0, u1 = MINT_AXIS - 7.0, MINT_AXIS + 7.0
    front = v_wall - 4.6
    podium = 1.5
    s0 = u0 - facade.u
    _pane(p, facade, s0, s0 + 14.0, podium, MINT_HIGH - 1.6, MINT_STONE, k=0.86)
    _mint_door(p, Face(f, facade.u, v_wall - 0.02, True), MINT_AXIS - facade.u, 2.4, 5.6 + podium)
    for s in (s0 + 2.3, s0 + 4.6, s0 + 9.4, s0 + 11.7):
        _mint_barred_window(
            p, Face(f, facade.u, v_wall - 0.02, True), s, podium + 0.6, podium + 3.6, 1.1
        )
    p.glaze(
        [
            facade.at(s0, podium),
            facade.at(s0 + 14.0, podium),
            facade.at(s0 + 14.0, MINT_HIGH - 1.6),
            facade.at(s0, MINT_HIGH - 1.6),
        ],
        (24, 20, 30),
        0.3,
    )
    steps = 8
    for k in range(steps):
        out = 3.4 * (steps - k) / steps
        _hall(
            p,
            f,
            (u0 - 0.6, u1 + 0.6, front - out, v_wall),
            0,
            podium * (k + 1) / steps,
            MINT_DRESSING,
            shade(MINT_DRESSING, 1.06),
        )
    _hall(p, f, (u0, u1, front, v_wall), 0, podium, MINT_STONE, shade(MINT_PAVING, 1.05))
    for su in (u0 + 0.3, u1 - 0.3):
        _hall(
            p,
            f,
            (su - 0.9, su + 0.9, front - 3.6, front - 0.2),
            0,
            podium + 0.5,
            MINT_DRESSING,
            shade(MINT_DRESSING, 1.05),
        )
    columns = [u0 + 0.9 + k * (14.0 - 1.8) / 5 for k in range(6)]
    top = MINT_HIGH - 1.6
    for cu in (columns[0], columns[-1]):
        _mint_column(p, f, cu, v_wall - 1.6, podium, top, 0.46)
    for cu in columns:
        _mint_column(p, f, cu, front + 0.7, podium, top, 0.5)
    lit, side = _hall(
        p, f, (u0, u1, front, v_wall), top, MINT_HIGH, MINT_DRESSING, shade(MINT_LEAD, 1.08)
    )
    for face, width in ((lit, 14.0), (side, v_wall - front)):
        _rod(p, face, (0, top + 0.5), (width, top + 0.5), 0.06, shade(MINT_DRESSING, 0.74))
        _pane(p, face, 0, width, top + 0.55, top + 1.25, MINT_STONE, k=1.0)
        s = 0.4
        while s < width - 0.2:
            _pane(p, face, s - 0.1, s + 0.1, top + 0.6, top + 1.2, MINT_DRESSING, o=0.04, k=0.9)
            s += 0.9
        _ledge(p, face, -0.2, width + 0.2, MINT_HIGH, 0.35, 0.25, MINT_DRESSING)
    rise = 3.4
    apex = MINT_HIGH + rise
    half = 7.0
    left_roof = [
        (u0 - 0.3, front - 0.3, MINT_HIGH),
        (MINT_AXIS, front - 0.3, apex + 0.1),
        (MINT_AXIS, v_wall + 1.0, apex + 0.1),
        (u0 - 0.3, v_wall + 1.0, MINT_HIGH),
    ]
    right_roof = [
        (MINT_AXIS, front - 0.3, apex + 0.1),
        (u1 + 0.3, front - 0.3, MINT_HIGH),
        (u1 + 0.3, v_wall + 1.0, MINT_HIGH),
        (MINT_AXIS, v_wall + 1.0, apex + 0.1),
    ]
    _face(p, f, left_roof, MINT_LEAD, 0.75)
    _face(p, f, right_roof, MINT_LEAD, 0.75)
    for k in range(1, 12):
        t = k / 12
        a = (u0 - 0.3 + (MINT_AXIS - u0 + 0.3) * t, MINT_HIGH + (apex + 0.1 - MINT_HIGH) * t)
        _bar(
            p,
            f.at(a[0], front - 0.3, a[1]),
            f.at(a[0], v_wall + 1.0, a[1]),
            0.05 * m,
            shade(MINT_LEAD, 1.15),
        )
        b = (u1 + 0.3 - (u1 + 0.3 - MINT_AXIS) * t, MINT_HIGH + (apex + 0.1 - MINT_HIGH) * t)
        _bar(
            p,
            f.at(b[0], front - 0.3, b[1]),
            f.at(b[0], v_wall + 1.0, b[1]),
            0.05 * m,
            shade(MINT_LEAD, 0.8),
        )
    face = Face(f, u0, front, True)
    tympanum = [face.at(0, MINT_HIGH), face.at(14.0, MINT_HIGH), face.at(half, apex)]
    p.polygon(tympanum, face.tone(MINT_STONE, 0.94))
    gap = 1.9
    for a, b in (
        ((-0.4, MINT_HIGH - 0.05), (half - gap, apex - rise * gap / half + 0.2)),
        ((half + gap, apex - rise * gap / half + 0.2), (14.4, MINT_HIGH - 0.05)),
    ):
        _bar(
            p, face.at(a[0], a[1], 0.3), face.at(b[0], b[1], 0.3), 0.5 * m, face.tone(MINT_DRESSING)
        )
        _bar(
            p,
            face.at(a[0], a[1] - 0.22, 0.3),
            face.at(b[0], b[1] - 0.22, 0.3),
            0.12 * m,
            face.tone(MINT_DRESSING, 0.74),
        )
    _ledge(p, face, -0.3, 14.3, MINT_HIGH + 0.15, 0.3, 0.2, MINT_DRESSING)
    _mint_laurel(p, face, half - 2.0, half - 5.4, MINT_HIGH + 0.45, 0.15)
    _mint_laurel(p, face, half + 2.0, half + 5.4, MINT_HIGH + 0.45, 0.15)
    coin_r = 1.95
    _mint_coin(p, face, half, MINT_HIGH + 0.3 + coin_r, coin_r)
    for s, z in ((-0.2, MINT_HIGH + 0.3), (14.2, MINT_HIGH + 0.3)):
        x, y = face.at(s, z, 0.3)
        q = 0.38 * m
        p.polygon(
            [
                (x - q, y),
                (x + q, y),
                (x + q * 0.5, y - q * 1.6),
                (x, y - q * 2.6),
                (x - q * 0.5, y - q * 1.6),
            ],
            MINT_GOLD,
        )
        p.polygon(
            [(x, y), (x + q, y), (x + q * 0.5, y - q * 1.6), (x, y - q * 2.6)],
            shade(MINT_GOLD, 0.8),
        )


def _mint_stack(p: Painter, f: Frame, u: float, v: float, tall: float, rng: random.Random) -> None:
    """The press hall's octagonal stack of pale brick, lowered by CHIMNEY_SHARE: a square
    limestone base with a cornice, an eight-sided shaft tapering up, banded in stone and
    crowned with a band of copper gone green under a moulded cap, smoke drifting off it."""
    m = METRE
    tall *= CHIMNEY_SHARE
    brick = (206, 176, 130)
    base = 3.2
    q = 1.6
    lit, side = _hall(p, f, (u - q, u + q, v - q, v + q), 0, base, MINT_STONE)
    for face in (lit, side):
        _ledge(p, face, -0.1, 2 * q + 0.1, base, 0.15, 0.25, MINT_DRESSING)
        _pane(p, face, 0, 2 * q, 0, 0.6, MINT_PLINTH)
    r0, r1 = 1.3, 0.85
    z0, z1 = base, tall
    sides = 8
    for k in range(sides):
        t0 = 2 * math.pi * k / sides + math.pi / sides
        t1 = t0 + 2 * math.pi / sides
        tm = (t0 + t1) / 2
        if math.cos(tm) - math.sin(tm) <= 0:
            continue
        light = 0.8 - 0.22 * math.sin(tm)
        quad = [
            f.at(u + r0 * math.cos(t0), v + r0 * math.sin(t0), z0),
            f.at(u + r0 * math.cos(t1), v + r0 * math.sin(t1), z0),
            f.at(u + r1 * math.cos(t1), v + r1 * math.sin(t1), z1),
            f.at(u + r1 * math.cos(t0), v + r1 * math.sin(t0), z1),
        ]
        p.polygon(quad, shade(brick, light))
        h = z0 + 0.4
        while h < z1 - 0.3:
            fr = (h - z0) / (z1 - z0)
            rr = r0 + (r1 - r0) * fr
            _bar(
                p,
                f.at(u + rr * math.cos(t0), v + rr * math.sin(t0), h),
                f.at(u + rr * math.cos(t1), v + rr * math.sin(t1), h),
                0.03 * m,
                shade(brick, light * 0.84),
            )
            h += 0.3
        for fr in (0.33, 0.66):
            h = z0 + (z1 - z0) * fr
            rr = r0 + (r1 - r0) * fr + 0.04
            _bar(
                p,
                f.at(u + rr * math.cos(t0), v + rr * math.sin(t0), h),
                f.at(u + rr * math.cos(t1), v + rr * math.sin(t1), h),
                0.2 * m,
                shade(MINT_DRESSING, light),
            )
    _gas_drum(p, f, u, v, r1 + 0.12, z1 - 1.0, z1 - 0.3, MINT_VERDIGRIS, steps=8)
    _gas_drum(p, f, u, v, r1 + 0.28, z1 - 0.3, z1, MINT_DRESSING, steps=8)
    _gas_disc(p, f, u, v, r1 + 0.28, z1, shade(MINT_DRESSING, 1.04), steps=8)
    _gas_disc(p, f, u, v, r1 - 0.15, z1, (34, 30, 30), steps=8)
    x, y = f.at(u, v, z1)
    _silver_fumes(p, x, y, 1.4, MINT_SMOKE, 4)


def _mint_press_hall(
    p: Painter, f: Frame, ground: tuple[float, float, float, float], rng: random.Random
) -> None:
    """The coining press hall in the mint's yard: coursed sandstone dressed in limestone, pilasters
    at its corners, tall round-headed windows, its great door open on a screw press with its
    weighted arm and the glow of the annealing furnace behind, under a roof of green copper with a
    louvred lantern along its ridge."""
    u0, u1, v0, v1 = ground
    long, deep = u1 - u0, v1 - v0
    high = 6.4
    lit, side = _hall(p, f, ground, 0, high, MINT_ASHLAR)
    for face, width in ((lit, long), (side, deep)):
        _ashlar_courses(p, Wall(face, width, high), 0.8, high, MINT_ASHLAR, rng)
        _pane(p, face, 0, width, 0, 0.8, MINT_PLINTH)
        _ledge(p, face, -0.04, width + 0.04, 0.85, 0.12, 0.12, MINT_DRESSING)
        _ledge(p, face, -0.1, width + 0.1, high, 0.3, 0.35, MINT_DRESSING)
        for s in (0.0, width):
            s0, s1 = (0.0, 0.5) if s == 0 else (width - 0.5, width)
            _pane(p, face, s0, s1, 0.85, high - 0.35, MINT_DRESSING, o=0.06, k=0.97)
    door_s, door_w, door_h = long * 0.3, 2.6, 4.2
    r = door_w / 2
    arc = [
        lit.at(door_s + r * math.cos(a), door_h - r + r * math.sin(a))
        for a in np.linspace(0, math.pi, 12)
    ]
    opening = [lit.at(door_s + r, 0), *arc, lit.at(door_s - r, 0)]
    p.polygon(
        [
            lit.at(door_s + r + 0.35, 0),
            *[
                lit.at(door_s + (r + 0.35) * math.cos(a), door_h - r + (r + 0.35) * math.sin(a))
                for a in np.linspace(0, math.pi, 12)
            ],
            lit.at(door_s - r - 0.35, 0),
        ],
        MINT_DRESSING,
    )
    with _seen_through(p, opening):
        p.polygon(opening, (46, 38, 36))
        p.polygon(
            [f.at(u0, v0, 0), f.at(u1, v0, 0), f.at(u1, v1, 0), f.at(u0, v1, 0)], (92, 80, 70)
        )
        fu, fv = u0 + door_s - 1.6, v0 + 2.6
        fl, _ = _hall(
            p, f, (fu - 0.9, fu + 0.9, fv - 0.6, fv + 0.6), 0, 1.5, (120, 70, 52), (90, 60, 50)
        )
        _pane(p, fl, 0.4, 1.4, 0.3, 1.0, MINT_FIRE)
        _pane(p, fl, 0.6, 1.2, 0.4, 0.85, (255, 226, 150))
        x, y = fl.at(0.9, 0.0, 0.6)
        p.soft(
            [(x - 1.6 * METRE, y - 0.5 * METRE, x + 1.6 * METRE, y + 0.5 * METRE)],
            MINT_FIRE,
            0.45,
            0.4 * METRE,
        )
        pu, pv = u0 + door_s - 0.5, v0 + 1.0
        steel = (120, 124, 132)
        _hall(
            p,
            f,
            (pu - 0.5, pu + 0.5, pv - 0.4, pv + 0.4),
            0,
            0.9,
            shade(steel, 0.8),
            shade(steel, 1.1),
        )
        for su in (-0.38, 0.38):
            _bar(p, f.at(pu + su, pv, 0.9), f.at(pu + su, pv, 2.7), 0.2 * METRE, steel)
        _bar(p, f.at(pu - 0.55, pv, 2.75), f.at(pu + 0.55, pv, 2.75), 0.36 * METRE, steel)
        _bar(p, f.at(pu, pv, 3.3), f.at(pu, pv, 1.2), 0.14 * METRE, (196, 198, 204))
        _bar(
            p,
            f.at(pu - 1.4, pv - 0.5, 3.35),
            f.at(pu + 1.4, pv + 0.5, 3.2),
            0.12 * METRE,
            shade(steel, 0.7),
        )
        for su, sv, zz in ((-1.4, -0.5, 3.35), (1.4, 0.5, 3.2)):
            x, y = f.at(pu + su, pv + sv, zz)
            q = 0.32 * METRE
            p.ellipse(x - q, y - q, x + q, y + q, shade(steel, 0.66))
            p.blob(x - q * 0.5, y - q * 0.6, x - q * 0.05, y - q * 0.15, shade(steel, 1.2))
        x, y = f.at(pu, pv, 1.05)
        q = 0.16 * METRE
        p.ellipse(x - q, y - q * 0.5, x + q, y + q * 0.5, MINT_SILVER)
        _glint(p, x, y - 0.1 * METRE, 0.2 * METRE)
    for s in (long * 0.62, long * 0.86):
        _mint_arch_window(p, lit, s, 1.6, high - 1.0, 1.3)
    for s in (deep * 0.3, deep * 0.7):
        _mint_arch_window(p, side, s, 1.6, high - 1.0, 1.3)
    rise = 2.6
    half = deep / 2
    k = rise / half
    e = 0.4
    ze = high - e * k
    run = long + 0.6
    top = ((0.0, half + e), (run, half + e))
    front = Slope((u0 - 0.3, v0 - e, ze), (1, 0), (0, 1), k, run, top)
    back = Slope((u1 + 0.3, v1 + e, ze), (-1, 0), (0, -1), k, run, top)
    _roof_plane(p, f, back, shade(MINT_VERDIGRIS, 0.66), "seam", rng)
    gable = [side.at(0, high), side.at(deep, high), side.at(half, high + rise)]
    p.polygon(gable, side.tone(MINT_ASHLAR))
    _ashlar_courses(p, Wall(side, deep, high, high + rise), high, high + rise, MINT_ASHLAR, rng)
    _roof_plane(p, f, front, MINT_VERDIGRIS, "seam", rng)
    _caps(p, f, front, MINT_VERDIGRIS)
    for a, b in (
        (side.at(-0.3, ze), side.at(half, high + rise + 0.15)),
        (side.at(half, high + rise + 0.15), side.at(deep + 0.3, ze)),
    ):
        _bar(p, a, b, 0.3 * METRE, side.tone(MINT_DRESSING))
    ox, oy = side.at(half, high + 1.0)
    q = 0.5 * METRE
    p.ellipse(ox - q * 1.4, oy - q * 1.4, ox + q * 1.4, oy + q * 1.4, side.tone(MINT_DRESSING))
    p.ellipse(ox - q, oy - q, ox + q, oy + q, side.tone(MINT_GLASS))
    vm = (v0 + v1) / 2
    lu0, lu1 = u0 + long * 0.2, u1 - long * 0.2
    w = 0.9
    zb = high + rise - w * k
    ll, ls = _hall(p, f, (lu0, lu1, vm - w, vm + w), zb, high + rise + 1.1, MINT_VERDIGRIS)
    for face, width in ((ll, lu1 - lu0), (ls, 2 * w)):
        z = zb + 0.25
        while z < high + rise + 1.0:
            _rod(p, face, (0.05, z), (width - 0.05, z), 0.08, shade(MINT_VERDIGRIS, 0.6))
            z += 0.25
    p.polygon(
        [
            f.at(lu0 - 0.2, vm - w - 0.25, high + rise + 1.1),
            f.at(lu1 + 0.2, vm - w - 0.25, high + rise + 1.1),
            f.at(lu1 + 0.2, vm, high + rise + 1.7),
            f.at(lu0 - 0.2, vm, high + rise + 1.7),
        ],
        MINT_VERDIGRIS,
    )
    p.polygon(
        [
            f.at(lu1 + 0.2, vm - w - 0.25, high + rise + 1.1),
            f.at(lu1 + 0.2, vm + w + 0.25, high + rise + 1.1),
            f.at(lu1 + 0.2, vm, high + rise + 1.7),
        ],
        shade(MINT_VERDIGRIS, 0.72),
    )


def _mint_van(p: Painter, f: Frame, u: float, v: float) -> None:
    """The armoured bullion van waiting in the yard by the strongroom door: a closed body 3.8 m long
    of dark green bound with iron straps and lined in gold, a small barred window, on four spoked
    wheels, its shafts lowered to the setts."""
    m = METRE
    long, half = 3.8, 0.95

    def wheel(cu: float, cv: float, r: float) -> None:
        x, y = f.at(cu, cv, r)
        p.ellipse(x - r * 0.62 * m, y - r * m, x + r * 0.62 * m, y + r * m, MINT_IRON)
        p.ellipse(
            x - r * 0.5 * m, y - r * 0.82 * m, x + r * 0.5 * m, y + r * 0.82 * m, (150, 64, 46)
        )
        for k in range(6):
            t = k * math.pi / 6
            _bar(
                p,
                (x - r * 0.5 * m * math.cos(t), y - r * 0.82 * m * math.sin(t)),
                (x + r * 0.5 * m * math.cos(t), y + r * 0.82 * m * math.sin(t)),
                0.06 * m,
                (110, 46, 34),
            )
        p.blob(x - 0.12 * m, y - 0.12 * m, x + 0.12 * m, y + 0.12 * m, MINT_GOLD)

    wheel(u - 1.2, v + half, 0.7)
    wheel(u + 1.2, v + half, 0.55)
    for side in (-0.3, 0.3):
        _bar(
            p,
            f.at(u + long / 2, v + side, 0.9),
            f.at(u + long / 2 + 3.2, v + side * 1.6, 0.1),
            0.1 * m,
            (96, 72, 50),
        )
    _hall(
        p,
        f,
        (u - long / 2 + 0.2, u + long / 2 - 0.2, v - half + 0.15, v + half - 0.15),
        0.7,
        1.0,
        (30, 30, 32),
    )
    lit, side = _hall(p, f, (u - long / 2, u + long / 2, v - half, v + half), 1.0, 2.9, MINT_VAN)
    for face, width in ((lit, long), (side, 2 * half)):
        for z in (1.1, 2.8):
            _rod(p, face, (0, z), (width, z), 0.1, MINT_IRON)
        for s in np.linspace(0.06, width - 0.06, 5 if width > 3 else 2):
            _rod(p, face, (s, 1.0), (s, 2.9), 0.09, MINT_IRON)
        _pane(p, face, 0.2, width - 0.2, 1.35, 2.55, MINT_VAN, k=0.88)
        for a, b in (
            ((0.2, 1.35), (width - 0.2, 1.35)),
            ((0.2, 2.55), (width - 0.2, 2.55)),
            ((0.2, 1.35), (0.2, 2.55)),
            ((width - 0.2, 1.35), (width - 0.2, 2.55)),
        ):
            _rod(p, face, a, b, 0.04, MINT_GOLD)
    _pane(p, lit, long / 2 - 0.35, long / 2 + 0.35, 2.0, 2.45, MINT_GLASS)
    for s in (long / 2 - 0.18, long / 2, long / 2 + 0.18):
        _rod(p, lit, (s, 2.0), (s, 2.45), 0.04, MINT_IRON, 0.03)
    roof = [
        f.at(u - long / 2 - 0.1, v - half - 0.1, 2.95),
        f.at(u + long / 2 + 0.1, v - half - 0.1, 2.95),
        f.at(u + long / 2 + 0.1, v + half + 0.1, 2.95),
        f.at(u - long / 2 - 0.1, v + half + 0.1, 2.95),
    ]
    p.polygon(roof, shade(MINT_VAN, 1.25))
    _bar(
        p,
        f.at(u - long / 2 - 0.1, v, 3.25),
        f.at(u + long / 2 + 0.1, v, 3.25),
        0.5 * m,
        shade(MINT_VAN, 1.1),
    )
    wheel(u - 1.2, v - half, 0.7)
    wheel(u + 1.2, v - half, 0.55)
    x, y = lit.at(0.4, 3.2)
    p.blob(x - 0.15 * m, y - 0.15 * m, x + 0.15 * m, y + 0.15 * m, (250, 220, 140))


def _mint_railing(p: Painter, f: Frame, a: tuple[float, float], b: tuple[float, float]) -> None:
    """Iron railings from (u, v) `a` to `b` on a low stone kerb: close upright bars between two
    rails, each bar ending in a gilt spear point."""
    m = METRE
    (au, av), (bu, bv) = a, b
    long = math.hypot(bu - au, bv - av)
    du, dv = (bu - au) / long, (bv - av) / long
    nu, nv = dv * 0.15, -du * 0.15
    p.polygon(
        [
            f.at(au - nu, av - nv, 0.3),
            f.at(bu - nu, bv - nv, 0.3),
            f.at(bu + nu, bv + nv, 0.3),
            f.at(au + nu, av + nv, 0.3),
        ],
        MINT_DRESSING,
    )
    p.polygon(
        [
            f.at(au - nu, av - nv, 0),
            f.at(bu - nu, bv - nv, 0),
            f.at(bu - nu, bv - nv, 0.3),
            f.at(au - nu, av - nv, 0.3),
        ],
        shade(MINT_DRESSING, 0.84),
    )
    for z in (0.5, 1.75):
        _bar(p, f.at(au, av, z), f.at(bu, bv, z), 0.06 * m, MINT_IRON)
    k = 0.0
    while k <= long:
        x0, y0 = f.at(au + du * k, av + dv * k, 0.3)
        x1, y1 = f.at(au + du * k, av + dv * k, 2.0)
        _bar(p, (x0, y0), (x1, y1), 0.05 * m, MINT_IRON)
        p.polygon(
            [(x1 - 0.06 * m, y1 + 0.02 * m), (x1 + 0.06 * m, y1 + 0.02 * m), (x1, y1 - 0.16 * m)],
            MINT_GOLD,
        )
        k += 0.24


def _mint_pier(p: Painter, f: Frame, u: float, v: float) -> None:
    """A gate pier of rusticated limestone 3 m tall with a cornice cap and a gilt ball."""
    m = METRE
    q = 0.45
    lit, side = _hall(p, f, (u - q, u + q, v - q, v + q), 0, 2.8, MINT_STONE)
    for face in (lit, side):
        for z in (0.6, 1.2, 1.8, 2.4):
            _rod(p, face, (0, z), (2 * q, z), 0.05, shade(MINT_STONE, 0.7))
    _hall(
        p,
        f,
        (u - q - 0.1, u + q + 0.1, v - q - 0.1, v + q + 0.1),
        2.8,
        3.1,
        MINT_DRESSING,
        shade(MINT_DRESSING, 1.05),
    )
    x, y = f.at(u, v, 3.45)
    r = 0.3 * m
    p.ellipse(x - r, y - r, x + r, y + r, MINT_GOLD)
    p.blob(x - r * 0.6, y - r * 0.6, x - r * 0.1, y - r * 0.1, (255, 240, 190))


def mint() -> Sprite:
    """A mint in a big town, a neoclassical palace of pale limestone: a rusticated ground floor
    barred with iron, a piano nobile of tall windows, a balustrade, a copper-green dome on a drum,
    and before it a portico of six columns up a flight of steps under a pediment bearing a great
    coin of gold in a ring of silver; beside it a yard behind gilt-tipped railings with the coining
    press hall under its copper roof and its octagonal stack, and the armoured bullion van at the
    strongroom door under guard."""
    rng = random.Random(53)
    p = Painter(56, 48, (28, 32))
    f = Frame(-1.2, 0)
    _, u1, v0, v1 = MINT_PALACE
    p.polygon(
        [
            f.at(MINT_AXIS - 8.5, -9.6),
            f.at(MINT_AXIS + 8.5, -9.6),
            f.at(MINT_AXIS + 8.5, v0),
            f.at(MINT_AXIS - 8.5, v0),
        ],
        MINT_PAVING,
    )
    for k in range(1, 9):
        uu = MINT_AXIS - 8.5 + 17.0 * k / 9
        _bar(p, f.at(uu, -9.6), f.at(uu, v0), 0.04 * METRE, shade(MINT_PAVING, 0.86))
    _mint_setts(p, f, (u1, 17.0, -6.0, 4.0))
    _mint_setts(p, f, (u1, 8.0, 4.0, 11.0))
    _mint_stack(p, f, 9.0, 13.5, 30, rng)
    lit, _ = _mint_palace(p, f, MINT_PALACE, rng)
    _mint_dome(p, f, MINT_AXIS, (v0 + v1) / 2 + 0.5, MINT_HIGH + 1.05)
    _mint_portico(p, f, lit, rng)
    _mint_press_hall(p, f, (8.0, 16.5, 4.0, 11.0), rng)
    _mint_railing(p, f, (17.0, 4.0), (17.0, -6.0))
    _mint_strongboxes(p, f, u1 + 0.75, v0 + 0.5)
    _mint_porter(p, f, u1 + 2.2, v0 + 0.3)
    _vault_guard(p, f, u1 + 1.0, v0 - 1.0)
    _mint_van(p, f, u1 + 5.6, v0 + 1.2)
    _mint_railing(p, f, (u1 + 0.2, -6.0), (9.6, -6.0))
    _mint_railing(p, f, (12.6, -6.0), (17.0, -6.0))
    for pu in (9.6, 12.6, 17.0):
        _mint_pier(p, f, pu, -6.0)
    for su in (MINT_AXIS - 6.8, MINT_AXIS + 6.8):
        _gas_lamp(p, f, su, -9.0)
    _vault_guard(p, f, MINT_AXIS - 3.0, -8.6)
    _vault_guard(p, f, MINT_AXIS + 3.0, -8.6)
    return p.sprite()
