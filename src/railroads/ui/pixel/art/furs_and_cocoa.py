"""Raw producers of furs and cocoa, measured in metres by the house (parts.METRE): a trapper's
camp of grey logs in a northern spruce wood, a mink ranch of long open-sided shed rows, and a
cocoa fazenda with its drying platforms and pod-hung trees under taller shade trees."""

import math
import random
from collections.abc import Callable
from itertools import pairwise

from railroads.ui.pixel.art import grounds
from railroads.ui.pixel.art.farms import _laid
from railroads.ui.pixel.art.homes import (
    FIELDSTONE,
    SHADED,
    Face,
    Frame,
    Roof,
    Slope,
    Wall,
    _band,
    _boarding,
    _caps,
    _casement,
    _door,
    _hall,
    _pane,
    _rod,
    _roof_plane,
    _stack,
    _strip,
    _verge_shadow,
)
from railroads.ui.pixel.art.painter import RGB, WINDOW, Painter, Point, Sprite, shade
from railroads.ui.pixel.art.parts import BEAST, METRE, _bar, _turned
from railroads.ui.pixel.art.yards import (
    LEFT_WING,
    SITE,
    by_left,
    by_right,
    clear_of,
    left_wing,
    right_wing,
    standing,
    yard,
)

M = METRE

CAST: RGB = (24, 22, 30)

# The trapper's camp.
GREY_LOG: RGB = (140, 134, 124)
CHINK: RGB = (176, 170, 150)
LOG_END: RGB = (178, 156, 120)
SHAKE: RGB = (112, 102, 88)
MOSS: RGB = (104, 120, 70)
POLE: RGB = (168, 158, 140)
TIN: RGB = (196, 200, 204)
HOOP: RGB = (206, 184, 136)
RAWHIDE: RGB = (220, 200, 160)
BEAVER: RGB = (118, 76, 44)
RUSSET: RGB = (156, 86, 44)
FLESH: RGB = (222, 196, 150)
FOX: RGB = (200, 104, 46)
MARTEN: RGB = (86, 58, 40)
BIRCHBARK: RGB = (228, 214, 186)
PITCH: RGB = (60, 46, 38)
SPLIT: RGB = (206, 178, 128)
BARK: RGB = (98, 80, 62)
TRAP_IRON: RGB = (70, 70, 74)
NEEDLES: tuple[RGB, RGB, RGB] = ((30, 52, 38), (44, 72, 50), (66, 96, 64))
SMOKE: RGB = (222, 222, 226)


def _cast(
    p: Painter, f: Frame, ground: tuple[float, float, float, float], high: float, k: float = 0.22
) -> None:
    """The shadow a block `high` metres tall on `ground` (u0, u1, v0, v1) casts over the ground
    away from the light, to the right."""
    u0, u1, v0, v1 = ground
    d = high * k
    a = f.at
    p.glaze(
        [a(u0, v0), a(u1, v0), a(u1 + d, v0 + d), a(u1 + d, v1 + d), a(u0 + d, v1 + d), a(u0, v1)],
        CAST,
        0.28,
    )


def _patches(
    p: Painter, f: Frame, spots: list[tuple[float, float, float, float]], colour: RGB, alpha: float
) -> None:
    """Soft patches of `colour` on the ground at (u, v), `wide` across and `deep` back, melting
    into the land round them."""
    blobs = []
    for u, v, wide, deep in spots:
        x, y = f.at(u, v)
        blobs.append((x - wide * M, y - deep * M / 2, x + wide * M, y + deep * M / 2))
    p.soft(blobs, colour, alpha, 1.0)


def _trodden(
    p: Painter, f: Frame, spots: list[tuple[float, float, float]], strength: float
) -> None:
    """Earth trodden bare round each of `spots` (u, v, r): rounds `r` metres across feathered
    into the land (farms._laid)."""
    blobs = []
    for u, v, r in spots:
        x, y = f.at(u, v)
        w = r * math.sqrt(2) * M
        blobs.append((x - w, y - w / 2, x + w, y + w / 2))
    _laid(p, blobs, "earth", strength)


def _oval_glaze(
    p: Painter, left: float, top: float, right: float, bottom: float, colour: RGB, alpha: float
) -> None:
    """An oval of `colour` laid `alpha` opaque over what is drawn, such as the shadow at a
    thing's foot, so the ground under it still shows through."""
    cx, cy, rx, ry = (left + right) / 2, (top + bottom) / 2, (right - left) / 2, (bottom - top) / 2
    p.glaze(
        [
            (cx + rx * math.cos(t), cy + ry * math.sin(t))
            for t in [2 * math.pi * i / 16 for i in range(16)]
        ],
        colour,
        alpha,
    )


def _disc(
    p: Painter, face: Face, s: float, z: float, r: float, colour: RGB, o: float = 0, k: float = 1
) -> None:
    """A round disc `r` metres across lying in a wall's plane, centred `s` along it and `z` up."""
    p.polygon(
        [
            face.at(s + r * math.cos(t), z + r * math.sin(t), o)
            for t in [2 * math.pi * i / 14 for i in range(14)]
        ],
        face.tone(colour, k),
    )


def _gable_roof(
    p: Painter,
    f: Frame,
    long: float,
    deep: float,
    high: float,
    rise: float,
    roof: RGB,
    cover: str,
    gable: RGB,
    rng: random.Random,
    *,
    eave: float = 0.35,
    verge: float = 0.3,
    dress_gable: Callable[[Wall], None] | None = None,
    board: RGB | None = None,
) -> Roof:
    """A gable roof over a block `long` by `deep` with walls `high`, its ridge `rise` over them
    along the lit wall and its gable on the shaded wall, overhanging at its eaves and verges:
    the back plane, the gable, filled with `gable` and dressed by `dress_gable(wall)`, the front
    plane with its capping and a bargeboard up the verge."""
    k = rise / (deep / 2)
    ze, zt = high - eave * k, high + rise
    run, reach = long + 2 * verge, deep / 2 + eave
    top = ((0, reach), (run, reach))
    front = Slope((-verge, -eave, ze), (1, 0), (0, 1), k, run, top)
    back = Slope((long + verge, deep + eave, ze), (-1, 0), (0, -1), k, run, top)
    end = Face(f, long, 0, False)
    _roof_plane(p, f, back, shade(roof, 0.62), cover, rng)
    p.polygon(
        [end.at(0, high - 0.05), end.at(deep, high - 0.05), end.at(deep / 2, zt)], end.tone(gable)
    )
    wall = Wall(end, deep, high, zt)
    if dress_gable is not None:
        dress_gable(wall)
    _verge_shadow(p, wall)
    _strip(p, f, back, 0, verge, shade(roof, 0.62))
    _roof_plane(p, f, front, roof, cover, rng)
    _caps(p, f, front, roof)
    edge = board or shade(roof, 0.55)
    _band(
        p,
        f,
        [(long + verge, -eave, ze), (long + verge, deep / 2, zt), (long + verge, deep + eave, ze)],
        0.18,
        shade(edge, SHADED),
    )
    _band(p, f, [front.spot(0, 0), front.spot(run, 0)], 0.14, shade(edge, 0.9))
    return Roof((front, back))


def _end_on_roof(
    p: Painter,
    f: Frame,
    long: float,
    deep: float,
    high: float,
    rise: float,
    roof: RGB,
    cover: str,
    gable: RGB,
    rng: random.Random,
    *,
    eave: float = 0.35,
    verge: float = 0.3,
    dress_gable: Callable[[Wall], None] | None = None,
    board: RGB | None = None,
) -> Roof:
    """A gable roof over a block `long` by `deep` with walls `high`, its ridge `rise` over them
    running back from its lit wall, which rises into the gable, so its eaves run along the
    shaded wall: the far plane, the gable, filled with `gable` and dressed by
    `dress_gable(wall)`, the near plane with its capping and a bargeboard up the verge."""
    k = rise / (long / 2)
    ze, zt = high - eave * k, high + rise
    run, reach = deep + 2 * verge, long / 2 + eave
    top = ((0, reach), (run, reach))
    near = Slope((long + eave, -verge, ze), (0, 1), (-1, 0), k, run, top)
    far = Slope((-eave, deep + verge, ze), (0, -1), (1, 0), k, run, top)
    end = Face(f, 0, 0, True)
    _roof_plane(p, f, far, shade(roof, 0.9), cover, rng)
    p.polygon(
        [end.at(0, high - 0.05), end.at(long, high - 0.05), end.at(long / 2, zt)], end.tone(gable)
    )
    wall = Wall(end, long, high, zt)
    if dress_gable is not None:
        dress_gable(wall)
    _verge_shadow(p, wall)
    _strip(p, f, far, run - verge, run, shade(roof, 0.9))
    _roof_plane(p, f, near, shade(roof, SHADED), cover, rng)
    _caps(p, f, near, shade(roof, SHADED))
    edge = board or shade(roof, 0.55)
    _band(
        p, f, [(-eave, -verge, ze), (long / 2, -verge, zt), (long + eave, -verge, ze)], 0.18, edge
    )
    _band(p, f, [near.spot(0, 0), near.spot(run, 0)], 0.14, shade(edge, 0.9 * SHADED))
    return Roof((near, far))


# The trapper's camp ------------------------------------------------------------------------


def _log_courses(
    p: Painter, wall: Wall, z0: float, z1: float, wood: RGB, rng: random.Random, course: float
) -> None:
    """Round logs laid one on another over a wall from `z0` up to `z1`, each `course` thick, lit
    along its upper side and shaded under it, with pale chinking in the seams between them."""
    face = wall.face
    z = z0
    while z < z1 - 0.02:
        top = min(z + course, z1)
        s0, s1 = wall.extent(z + 0.02)
        tint = shade(wood, rng.uniform(0.9, 1.08))
        _pane(p, face, s0, s1, z, top, tint)
        lo, hi = wall.extent(top - 0.02)
        _pane(p, face, lo, hi, z + (top - z) * 0.55, top - (top - z) * 0.12, tint, k=1.16)
        _pane(p, face, s0, s1, z, z + (top - z) * 0.28, tint, k=0.76)
        _rod(p, face, (s0, z), (s1, z), 0.05, CHINK)
        for _ in range(int((s1 - s0) / 1.6)):
            s, mid = rng.uniform(s0 + 0.2, s1 - 0.6), z + (top - z) * 0.5
            _rod(p, face, (s, mid), (s + rng.uniform(0.3, 0.6), mid), 0.025, shade(tint, 0.72))
        z = top


def _log_corner(
    p: Painter,
    f: Frame,
    u: float,
    v: float,
    z0: float,
    z1: float,
    course: float,
    wood: RGB,
    lit_first: bool,
    out: tuple[float, float],
) -> None:
    """The saddle-notched corner of a log wall at (u, v): logs crossing in turn and running on
    past it by `out` metres, along u where they lie in the lit walls and along v where they lie
    in the end walls, their sawn ends showing where they face the light or the viewer."""
    du, dv = out
    k = 0 if lit_first else 1
    z = z0
    r = course / 2
    while z < z1 - 0.02:
        zc = z + r
        if k % 2 == 0:
            stub = Face(f, min(u, u + du), v, True)
            _pane(p, stub, 0, abs(du), zc - r, zc + r, shade(wood, 0.96))
            _pane(p, stub, 0, abs(du), zc + r * 0.1, zc + r * 0.75, wood, k=1.16)
            if du > 0:
                _disc(p, Face(f, u + du, v - r, False), r, zc, r * 1.02, LOG_END)
                _disc(p, Face(f, u + du, v - r, False), r, zc, r * 0.45, shade(LOG_END, 0.86))
        else:
            if dv < 0:
                stub = Face(f, u, v + dv, False)
                _pane(p, stub, 0, -dv, zc - r, zc + r, wood, k=0.96)
                _disc(p, Face(f, u - r, v + dv, True), r, zc, r * 1.02, LOG_END)
                _disc(p, Face(f, u - r, v + dv, True), r, zc, r * 0.45, shade(LOG_END, 0.86))
            else:
                stub = Face(f, u, v, False)
                _pane(p, stub, 0, dv, zc - r, zc + r, wood, k=0.96)
        z += course
        k += 1


def _snowshoe(p: Painter, face: Face, s: float, z: float, o: float = 0.06) -> None:
    """A snowshoe hung on a wall by its toe from (s, z): a bent ash frame round a web of
    rawhide, its tail hanging down."""
    long, half = 1.05, 0.21

    def rim(grow: float) -> list[Point]:
        pts = []
        for i in range(17):
            t = math.pi * i / 16
            w = (half + grow) * math.sin(t) ** 0.8
            zz = z - (long + grow) * (1 - math.cos(t)) / 2
            pts.append((s - w, zz))
        for i in range(16, -1, -1):
            t = math.pi * i / 16
            w = (half + grow) * math.sin(t) ** 0.8
            zz = z - (long + grow) * (1 - math.cos(t)) / 2
            pts.append((s + w, zz))
        return [face.at(a, b, o) for a, b in pts]

    p.polygon(rim(0.05), face.tone(HOOP, 0.9))
    p.polygon(rim(-0.01), face.tone(RAWHIDE, 0.92))
    for t in (0.25, 0.42, 0.6, 0.78):
        zz = z - long * t
        w = half * math.sin(math.pi * math.acos(1 - 2 * t) / math.pi) ** 0.8
        _rod(p, face, (s - w, zz), (s + w, zz), 0.03, shade(HOOP, 0.8), o)
    _rod(p, face, (s, z - 0.08), (s, z - long + 0.05), 0.03, shade(HOOP, 0.8), o)


def _trap(p: Painter, face: Face, s: float, z: float) -> None:
    """A steel trap hung from a peg at (s, z): its chain, its jaws closed in a ring and its
    spring."""
    _rod(p, face, (s, z), (s + 0.02, z - 0.35), 0.03, TRAP_IRON, 0.06)
    a = face.at
    ring = [
        a(s + 0.15 * math.cos(t), z - 0.5 + 0.15 * math.sin(t), 0.06)
        for t in [2 * math.pi * i / 12 for i in range(13)]
    ]
    for b, c in pairwise(ring):
        _bar(p, b, c, 0.05 * M, face.tone(TRAP_IRON, 1.2))
    _rod(p, face, (s - 0.04, z - 0.62), (s + 0.04, z - 0.95), 0.06, TRAP_IRON, 0.06)


def _moss(p: Painter, f: Frame, slope: Slope, rng: random.Random) -> None:
    """Moss grown over an old roof of shakes in soft patches, thickest low down by the eaves
    where the damp lies longest, and in a few tufts along the ridge."""
    for _ in range(9):
        a = rng.uniform(0.4, slope.length - 0.6)
        b = rng.choice((rng.uniform(0.05, 0.6), rng.uniform(0.05, slope.reach(a) - 0.2)))
        wide, deep = rng.uniform(0.3, 0.8), rng.uniform(0.15, 0.4)
        corners = [
            (a + wide * math.cos(t) * rng.uniform(0.7, 1.1), b + deep * math.sin(t))
            for t in [2 * math.pi * i / 7 for i in range(7)]
        ]
        p.glaze([f.spot(slope.spot(*c)) for c in corners], MOSS, rng.uniform(0.3, 0.5))


def _trapper_cabin(p: Painter, f: Frame, rng: random.Random) -> tuple[float, float]:
    """A trapper's cabin 7.6 by 5 m of grey weathered round logs, saddle-notched at the corners,
    on a sill of fieldstones: a plank door with a latch, a small four-paned window, beaver
    pelts in their hoops, snowshoes and steel traps hung on its wall, firewood stacked under its
    eaves, a roof of grey cedar
    shakes grown over with moss, boards in its gable round a loft door, and a great fieldstone
    chimney built up against its gable, smoking. Returns the top of the chimney."""
    long, deep, high, rise, course = 7.6, 5.0, 2.35, 1.9, 0.27
    _cast(p, f, (0, long + 0.9, 0, deep), high + rise * 0.6)
    _hall(p, f, (0, long, 0, deep), 0, 0.3, shade(FIELDSTONE, 0.8), None)
    lit, side = _hall(p, f, (0, long, 0, deep), 0.3, high, GREY_LOG)
    _log_courses(p, Wall(lit, long, high), 0.3, high, GREY_LOG, rng, course)
    _log_courses(p, Wall(side, deep, high), 0.3 + course / 2, high, GREY_LOG, rng, course)
    door, window = 2.85, 6.85
    _pane(p, lit, door - 0.5, door + 0.5, 0.3, 2.05, shade(GREY_LOG, 0.5))
    _pane(p, lit, door - 0.42, door + 0.46, 0.3, 2.0, (112, 92, 70))
    for k in range(1, 5):
        sx = door - 0.42 + 0.88 * k / 5
        _rod(p, lit, (sx, 0.34), (sx, 1.96), 0.03, (84, 68, 52))
    for zz in (0.65, 1.65):
        _rod(p, lit, (door - 0.4, zz), (door + 0.44, zz), 0.08, (92, 76, 58))
    _rod(p, lit, (door + 0.12, 1.15), (door + 0.38, 1.15), 0.05, TRAP_IRON, 0.04)
    _casement(p, lit, window, 1.05, 1.85, 0.8, GREY_LOG, (200, 190, 168), glass=WINDOW)
    for s, fur in ((4.15, BEAVER), (5.1, RUSSET)):
        _rod(p, lit, (s, 2.12), (s, 1.95), 0.04, RAWHIDE, 0.05)
        _hoop_pelt(p, lit, s, 1.5, 0.44, fur, 0.06)
    _snowshoe(p, lit, 5.8, 2.0)
    _snowshoe(p, lit, 6.15, 1.95)
    for s in (0.95, 1.35):
        _trap(p, lit, s, 2.05)
    _rod(p, lit, (0.7, 2.06), (1.6, 2.06), 0.05, shade(POLE, 0.7), 0.05)
    end = Face(f, long, 0, False)

    def gable(wall: Wall) -> None:
        s = 0.18
        while s < deep - 0.1:
            _rod(p, end, (s, high), (s, wall.top(s) - 0.05), 0.04, shade(GREY_LOG, 0.62))
            s += 0.32
        _pane(p, end, deep / 2 - 0.32, deep / 2 + 0.32, high + 0.3, high + 1.1, (70, 58, 48))
        _rod(
            p,
            end,
            (deep / 2 - 0.36, high + 1.14),
            (deep / 2 + 0.36, high + 1.14),
            0.06,
            shade(GREY_LOG, 0.8),
        )

    roof = _gable_roof(
        p,
        f,
        long,
        deep,
        high,
        rise,
        SHAKE,
        "plain",
        shade(GREY_LOG, 0.95),
        rng,
        eave=0.45,
        verge=0.35,
        dress_gable=gable,
    )
    _moss(p, f, roof.planes[0], rng)
    _log_corner(p, f, 0, 0, 0.3, high, course, GREY_LOG, True, (-0.35, -0.35))
    _log_corner(p, f, long, deep, 0.3, high, course, GREY_LOG, True, (0.35, 0.35))
    _log_corner(p, f, long, 0, 0.3, high, course, GREY_LOG, True, (0.35, -0.35))
    _woodrick(p, f, 0.25, 2.05, -0.55, rng, high=1.55)
    return _stone_chimney(p, f, long, deep / 2 + 0.2, high + rise + 0.9, rng)


def _stone_chimney(
    p: Painter, f: Frame, u: float, v: float, top: float, rng: random.Random
) -> tuple[float, float]:
    """A fieldstone chimney built against the outside of a gable standing at `u`, centred `v`
    along it: a broad breast to a sloping shoulder, and a stack up past the ridge capped with a
    slab. Returns where the smoke leaves it."""
    breast = (u, u + 0.8, v - 0.7, v + 0.7)
    shaft = (u, u + 0.6, v - 0.38, v + 0.38)
    shoulder = 1.9
    lit, side = _hall(p, f, breast, 0, shoulder, FIELDSTONE)
    a = f.at
    u0, u1, v0, v1 = breast
    p.polygon(
        [
            a(u1, v0, shoulder),
            a(u1, v1, shoulder),
            a(shaft[1], shaft[3], shoulder + 0.6),
            a(shaft[1], shaft[2], shoulder + 0.6),
        ],
        shade(FIELDSTONE, 0.92),
    )
    p.polygon(
        [
            a(u0, v0, shoulder),
            a(u1, v0, shoulder),
            a(shaft[1], shaft[2], shoulder + 0.6),
            a(u0, shaft[2], shoulder + 0.6),
        ],
        shade(FIELDSTONE, 1.06),
    )
    s_lit, s_side = _hall(p, f, shaft, shoulder + 0.6, top, FIELDSTONE, shade(FIELDSTONE, 0.7))
    for face, width, z0, z1 in (
        (lit, 0.8, 0, shoulder),
        (side, 1.4, 0, shoulder),
        (s_lit, 0.6, shoulder + 0.6, top),
        (s_side, 0.76, shoulder + 0.6, top),
    ):
        z = z0
        while z < z1 - 0.12:
            tall = min(rng.uniform(0.22, 0.34), z1 - z)
            s = -rng.uniform(0, 0.2)
            while s < width:
                stone = rng.uniform(0.22, 0.46)
                lo, hi = max(s, 0) + 0.03, min(s + stone, width) - 0.03
                if hi - lo > 0.06:
                    _pane(
                        p,
                        face,
                        lo,
                        hi,
                        z + 0.03,
                        z + tall - 0.03,
                        FIELDSTONE,
                        k=rng.uniform(0.78, 1.14),
                    )
                s += stone
            z += tall
    _hall(
        p,
        f,
        (shaft[0] - 0.08, shaft[1] + 0.08, shaft[2] - 0.08, shaft[3] + 0.08),
        top,
        top + 0.14,
        shade(FIELDSTONE, 1.1),
        shade(FIELDSTONE, 1.2),
    )
    x, y = f.at(u + 0.3, v, top + 0.14)
    return x, y


def _smoke(p: Painter, x: float, y: float) -> None:
    """A thin wisp of wood smoke rising from (x, y) and drifting away to the right."""
    blobs = []
    for i in range(5):
        r = (0.35 + 0.18 * i) * M
        cx, cy = x + 0.5 * i * M, y - (0.6 + 0.9 * i) * M
        blobs.append((cx - r, cy - r, cx + r, cy + r))
    p.soft(blobs, SMOKE, 0.75, 0.5)


def _woodrick(
    p: Painter, f: Frame, u0: float, u1: float, v: float, rng: random.Random, high: float = 1.4
) -> None:
    """Split firewood stacked crosswise in a rick along the ground at `v` from `u0` to `u1`, its
    split ends out, pale where the axe went through and barked round their rims."""
    deep = 0.5
    lit, _ = _hall(p, f, (u0, u1, v - deep, v), 0, high, shade(BARK, 0.7), shade(BARK, 0.9))
    m = M
    z, row = 0.08, 0
    while z < high - 0.05:
        s = 0.1 + (0.08 if row % 2 else 0)
        while s < u1 - u0 - 0.06:
            x, y = lit.at(s, z)
            r = rng.uniform(0.07, 0.095) * m
            wedge = rng.uniform(0, math.pi)
            p.polygon(
                [
                    (x + r * 1.1 * math.cos(wedge + t), y + r * math.sin(wedge + t))
                    for t in (0, 2.1, 4.2)
                ],
                shade(SPLIT, rng.uniform(0.86, 1.12)),
            )
            s += 0.16
        z += 0.14
        row += 1
    for s in (0.04, u1 - u0 - 0.04):
        _rod(p, lit, (s, 0), (s, high + 0.15), 0.08, shade(POLE, 0.8))


def _spruce(p: Painter, x: float, y: float, tall: float, wide: float, rng: random.Random) -> None:
    """A spruce of the northern woods standing on (x, y), `tall` metres high and `wide` across
    at its foot: a narrow spire of whorl on whorl of drooping boughs round its trunk, the boughs
    facing the light lit and those turned away dark, with its grey trunk showing under the
    lowest of them."""
    dark, mid, light = NEEDLES
    h, w = tall * M, wide * M / 2
    _oval_glaze(p, x - w * 1.1, y - w * 0.4, x + w * 2.0, y + w * 0.45, CAST, 0.3)
    _bar(p, (x, y + 0.1 * M), (x, y - 0.95 * h), 0.28 * M, (88, 76, 64))
    _bar(p, (x - 0.07 * M, y), (x - 0.07 * M, y - 0.15 * h), 0.08 * M, (128, 116, 100))
    whorls = max(8, round(tall / 0.7))
    for i in range(whorls):
        t = i / whorls
        level = y - (0.12 + 0.86 * t) * h
        reach = (w * (1 - t) ** 0.92 + 0.2 * M) * rng.uniform(0.85, 1.12)
        boughs = []
        for k in range(7):
            a = 2 * math.pi * (k + rng.uniform(-0.3, 0.3)) / 7 + i * 0.9
            r = reach * rng.uniform(0.75, 1.05)
            boughs.append((math.sin(a), a, r))
        for _, a, r in sorted(boughs):
            ca, sa = math.cos(a), math.sin(a)
            tip = (x + r * ca, level + 0.5 * r * sa + 0.32 * r)
            mid_pt = (x + r * 0.55 * ca, level + 0.5 * r * 0.55 * sa + 0.08 * r)
            thick = 0.22 * r + 0.25 * M
            lit = -0.75 * ca - 0.35 * sa
            colour = light if lit > 0.45 else mid if lit > -0.25 else dark
            under = shade(colour, 0.72)
            p.polygon(
                [
                    (x, level - thick * 0.5),
                    (mid_pt[0], mid_pt[1] - thick * 0.55),
                    tip,
                    (mid_pt[0], mid_pt[1] + thick * 0.35),
                    (x, level + thick * 0.4),
                ],
                under,
            )
            p.polygon(
                [
                    (x, level - thick * 0.5),
                    (mid_pt[0], mid_pt[1] - thick * 0.55),
                    tip,
                    (mid_pt[0], mid_pt[1] - thick * 0.05),
                    (x, level),
                ],
                colour,
            )
    _bar(p, (x, y - h * 0.96), (x, y - h * 1.02), 0.14 * M, mid)


def _hoop_pelt(p: Painter, face: Face, s: float, z: float, r: float, fur: RGB, o: float) -> None:
    """A beaver pelt stretched in a bent willow hoop `r` metres across hung at (s, z) on a
    rack: the pale hoop, the rawhide lacing round it and the round pelt inside, its fur lit on
    its upper left and thickest in a darker stripe down its back."""
    a = face.at
    _disc(p, face, s, z, r, HOOP, o)
    _disc(p, face, s, z, r * 0.88, shade(HOOP, 0.55), o)
    pelt = []
    for i in range(18):
        t = 2 * math.pi * i / 18
        rr = r * 0.72 * (1 + 0.07 * math.cos(2 * t))
        pelt.append(a(s + rr * 0.9 * math.cos(t), z + rr * math.sin(t), o))
    p.polygon(pelt, face.tone(fur))
    for i in range(12):
        t = 2 * math.pi * (i + 0.5) / 12
        _bar(
            p,
            a(s + r * 0.64 * math.cos(t), z + r * 0.68 * math.sin(t), o),
            a(s + r * 0.92 * math.cos(t), z + r * 0.92 * math.sin(t), o),
            0.03 * M,
            face.tone(RAWHIDE),
        )
    p.polygon(
        [
            a(s - r * 0.5, z + r * 0.15, o),
            a(s - r * 0.2, z + r * 0.62, o),
            a(s + r * 0.1, z + r * 0.5, o),
            a(s - r * 0.3, z + r * 0.05, o),
        ],
        face.tone(fur, 1.2),
    )
    p.polygon(
        [
            a(s - r * 0.12, z + r * 0.66, o),
            a(s + r * 0.12, z + r * 0.66, o),
            a(s + r * 0.16, z - r * 0.62, o),
            a(s - r * 0.16, z - r * 0.62, o),
        ],
        face.tone(fur, 0.78),
    )


def _fox_pelt(p: Painter, face: Face, s: float, z: float, o: float) -> None:
    """A red fox pelt hung by its nose from (s, z), cased fur side out: its narrow head, its
    body and its brush with a white tip, all down to about 1.5 m."""
    a = face.at

    def outline(points: list[tuple[float, float]]) -> list[Point]:
        return [a(s + ds, z - dz, o) for ds, dz in points]

    body = [
        (0, 0),
        (0.1, 0.12),
        (0.2, 0.4),
        (0.22, 0.85),
        (0.14, 1.05),
        (0.02, 1.0),
        (-0.1, 0.85),
        (-0.12, 0.4),
        (-0.08, 0.12),
    ]
    p.polygon(outline(body), face.tone(FOX))
    p.polygon(outline([(-0.04, 0.2), (0.06, 0.25), (0.06, 0.8), (-0.06, 0.8)]), face.tone(FOX, 0.8))
    brush = [(0.04, 0.95), (0.18, 1.0), (0.2, 1.3), (0.12, 1.58), (0.02, 1.6), (-0.06, 1.3)]
    p.polygon(outline(brush), face.tone(FOX, 1.08))
    p.polygon(
        outline([(0.0, 1.42), (0.16, 1.44), (0.1, 1.6), (0.02, 1.6)]), face.tone((244, 240, 232))
    )
    p.polygon(outline([(-0.02, 0.0), (0.08, 0.04), (0.04, 0.16)]), face.tone((60, 44, 36)))


def _fur_rack(p: Painter, f: Frame, u: float, v: float) -> None:
    """A rack of peeled poles 5 m long and 3.2 m high where the furs dry, the camp's catch hung
    out on it: beaver pelts stretched round in willow hoops, a red fox hung by its nose, and dark
    marten pelts turned on long narrow stretcher boards leaning against its post."""
    long, high = 5.2, 3.3
    face = Face(f, u, v, True)
    for s in (0.15, long - 0.15):
        x, y = f.at(u + s, v)
        _oval_glaze(p, x - 0.4 * M, y - 0.15 * M, x + 0.9 * M, y + 0.2 * M, CAST, 0.3)
    p.glaze(
        [
            f.at(u + 0.4, v + 0.4),
            f.at(u + long - 0.4, v + 0.4),
            f.at(u + long - 0.1, v + 1.3),
            f.at(u + 0.7, v + 1.3),
        ],
        CAST,
        0.14,
    )
    for s in (0.15, long - 0.15):
        _rod(p, face, (s, 0), (s, high + 0.15), 0.17, POLE)
        _rod(p, face, (s - 0.05, 0.05), (s - 0.05, high + 0.1), 0.05, shade(POLE, 1.18))
        _rod(p, face, (s - 0.18, high + 0.15), (s, high - 0.15), 0.08, POLE)
        _rod(p, face, (s + 0.18, high + 0.15), (s, high - 0.15), 0.08, shade(POLE, 0.85))
    _rod(p, face, (-0.3, high - 0.02), (long + 0.3, high - 0.02), 0.15, POLE)
    _rod(p, face, (-0.3, high + 0.04), (long + 0.3, high + 0.04), 0.05, shade(POLE, 1.2))
    hoops = ((0.95, 0.74, RUSSET), (2.55, 0.8, BEAVER), (4.1, 0.7, FLESH))
    for s, r, fur in hoops:
        _rod(p, face, (s, high - 0.08), (s, high - 0.28), 0.04, RAWHIDE, 0.03)
        _hoop_pelt(p, face, s, high - 0.28 - r, r, fur, 0.05)
    _fox_pelt(p, face, 1.75, high - 0.1, 0.12)
    for k, (s, lean) in enumerate(((long + 0.35, 0.45), (long + 0.72, 0.6))):
        board = Face(f, u, v - 0.45 - 0.3 * k, True)
        _rod(p, board, (s + lean, 0), (s, 2.2), 0.24, (206, 188, 150))
        _rod(
            p,
            board,
            (s + lean * 0.62, 0.8),
            (s + lean * 0.06, 2.05),
            0.22,
            MARTEN if k == 0 else shade(MARTEN, 1.3),
        )
        _rod(p, board, (s + lean * 0.5, 1.0), (s + lean * 0.12, 1.9), 0.06, shade(MARTEN, 1.7))


def _stilt_cache(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """A cache on stilts where the furs and stores are kept from the wolverines: a little log
    house 1.9 by 1.6 m under a roof of shakes, its door in its gable, on four peeled poles
    2.6 m high wrapped in tin so nothing can climb them, and a pole ladder leaning against it."""
    long, deep, legs, high, rise = 1.9, 1.6, 2.6, 1.25, 0.9
    _cast(p, f, (u, u + long, v, v + deep), legs + high, 0.3)
    g = f.moved(u, v)
    for du, dv in (
        (0.15, deep - 0.15),
        (long - 0.15, deep - 0.15),
        (0.15, 0.15),
        (long - 0.15, 0.15),
    ):
        x, y = g.at(du, dv)
        _bar(p, (x, y), (x, y - (legs + 0.1) * M), 0.2 * M, POLE)
        _bar(p, (x - 0.05 * M, y), (x - 0.05 * M, y - legs * M), 0.05 * M, shade(POLE, 1.15))
        _bar(p, (x, y - 1.1 * M), (x, y - 1.75 * M), 0.26 * M, TIN)
        _bar(
            p,
            (x - 0.06 * M, y - 1.12 * M),
            (x - 0.06 * M, y - 1.73 * M),
            0.07 * M,
            shade(TIN, 1.15),
        )
    _hall(
        p, g, (-0.15, long + 0.15, -0.15, deep + 0.15), legs - 0.12, legs, shade(POLE, 0.85), POLE
    )
    lit, side = _hall(p, g, (0, long, 0, deep), legs, legs + high, GREY_LOG)
    _log_courses(p, Wall(lit, long, legs + high), legs, legs + high, GREY_LOG, rng, 0.21)
    _log_courses(p, Wall(side, deep, legs + high), legs + 0.1, legs + high, GREY_LOG, rng, 0.21)
    _pane(p, side, 0.45, 1.15, legs + 0.12, legs + 1.0, (100, 82, 62))
    _rod(p, side, (0.5, legs + 0.55), (1.1, legs + 0.55), 0.06, (78, 64, 50))
    roofed = Frame(*g.at(0, 0, legs))
    _gable_roof(
        p,
        roofed,
        long,
        deep,
        high,
        rise,
        SHAKE,
        "plain",
        shade(GREY_LOG, 0.95),
        rng,
        eave=0.3,
        verge=0.25,
    )
    ladder = Face(g, -0.1, -0.6, True)
    for s in (0.35, 0.85):
        _rod(p, ladder, (s - 0.3, 0), (s, legs + 0.3), 0.08, shade(POLE, 0.9))
    for k in range(1, 7):
        t = k / 7
        _rod(
            p,
            ladder,
            (0.05 + 0.3 * t, (legs + 0.3) * t),
            (0.55 + 0.3 * t, (legs + 0.3) * t),
            0.05,
            shade(POLE, 0.8),
        )


def _bark_canoe(p: Painter, f: Frame, u: float, v: float) -> None:
    """A birchbark canoe 5 m long laid upside down over two trestles: pale bark sewn in panels
    with dark pitched seams, a dark gunwale and its ends sweeping down."""
    long, beam, rest = 5.0, 0.9, 0.55
    for s in (1.1, 3.9):
        for dv in (-0.45, 0.45):
            x, y = f.at(u + s, v + dv)
            _bar(p, (x - 0.25 * M, y), (x + 0.05 * M, y - rest * M), 0.08 * M, shade(POLE, 0.8))
            _bar(p, (x + 0.25 * M, y), (x - 0.05 * M, y - rest * M), 0.08 * M, shade(POLE, 0.7))
        _bar(p, f.at(u + s, v - 0.5, rest), f.at(u + s, v + 0.5, rest), 0.1 * M, POLE)

    def at(t: float, side: float) -> Point:
        w = beam / 2 * math.sin(math.pi * t) ** 0.55
        sweep = 0.28 * (abs(2 * t - 1) ** 6)
        keel = 0.36 * math.sin(math.pi * t) ** 0.4
        z = rest + 0.02 - sweep + keel * (1 - abs(side))
        return f.at(u + long * t, v + side * w, z)

    steps = [i / 20 for i in range(21)]
    far = [at(t, 1) for t in steps] + [at(t, 0) for t in reversed(steps)]
    p.polygon(far, shade(BIRCHBARK, 0.8))
    near = [at(t, 0) for t in steps] + [at(t, -1) for t in reversed(steps)]
    p.polygon(near, BIRCHBARK)
    for t in (0.18, 0.36, 0.5, 0.64, 0.82):
        _bar(p, at(t, 0), at(t + 0.01, -1), 0.05 * M, shade(BIRCHBARK, 0.7))
    for t0, t1 in pairwise(steps):
        _bar(p, at(t0, -1), at(t1, -1), 0.09 * M, PITCH)
        _bar(p, at(t0, 0), at(t1, 0), 0.05 * M, shade(BIRCHBARK, 1.08))
    for t in (0.0, 1.0):
        x, y = at(t, 0)
        p.blob(x - 0.12 * M, y - 0.1 * M, x + 0.12 * M, y + 0.1 * M, PITCH)


def _chopping_block(p: Painter, f: Frame, u: float, v: float) -> None:
    """A chopping block of sawn spruce with an axe left standing in it, and chips round it."""
    x, y = f.at(u, v)
    _oval_glaze(p, x - 0.9 * M, y - 0.3 * M, x + 0.9 * M, y + 0.35 * M, SPLIT, 0.6)
    _turned(p, x, y, [(0, 0.28 * M), (0.55 * M, 0.27 * M)], shade(BARK, 1.1), SPLIT)
    _bar(p, (x - 0.05 * M, y - 0.6 * M), (x + 0.45 * M, y - 1.2 * M), 0.07 * M, (176, 140, 92))
    _bar(p, (x - 0.12 * M, y - 0.54 * M), (x + 0.08 * M, y - 0.68 * M), 0.16 * M, TRAP_IRON)


def trapper() -> Sprite:
    """A trapper's camp in a clearing of the northern spruce woods: a cabin of grey logs with a
    smoking fieldstone chimney and snowshoes and traps on its wall, a rack before it hung with
    beaver pelts stretched in willow hoops, a red fox and marten on stretcher boards, a cache on
    stilts out of reach of the wolverines, a birchbark canoe laid over trestles, a rick of split
    firewood and a chopping block, with dark spruces standing close round it."""
    rng = random.Random(7)
    p = Painter(50, 40, (25, 27))
    f = Frame(*Frame(0, 0).at(-3.0, -2.0))
    _trodden(
        p,
        f,
        [
            (3.0, -1.4, 2.4),
            (-0.6, -2.0, 2.0),
            (-4.6, -2.6, 2.2),
            (-7.2, 0.8, 1.6),
            (8.6, -1.8, 1.8),
            (5.6, -4.4, 1.6),
        ],
        0.6,
    )
    trees = [
        (-2.5, 10.5, 18.0, 6.0),
        (4.5, 11.0, 21.0, 6.8),
        (10.5, 8.0, 16.0, 5.6),
        (-9.0, 7.0, 15.0, 5.2),
        (-12.5, 1.5, 12.0, 4.4),
    ]
    for u, v, tall, wide in sorted(trees, key=lambda t: t[0] - t[1]):
        _spruce(p, *f.at(u, v), tall, wide, rng)
    _stilt_cache(p, f, -8.0, 2.4, rng)
    sx, sy = _trapper_cabin(p, f, rng)
    _smoke(p, sx, sy)
    _spruce(p, *f.at(15.5, 2.5), 13.0, 4.8, rng)
    _chopping_block(p, f, 10.0, -1.4)
    _bark_canoe(p, f, 3.8, -5.0)
    _fur_rack(p, f, -7.0, -3.4)
    return p.sprite()


# The mink ranch -----------------------------------------------------------------------------

MINK: RGB = (58, 40, 32)
MINK_SHEEN: RGB = (104, 74, 54)
CHIN: RGB = (236, 232, 224)
MESH: RGB = (168, 174, 178)
NEST: RGB = (184, 156, 114)
SHED_WOOD: RGB = (132, 98, 70)
RUST_IRON: RGB = (150, 88, 62)
FELT: RGB = (98, 80, 68)
SAND: RGB = (204, 190, 152)
CREAM_BOARDS: RGB = (232, 222, 196)
WHITE_TRIM: RGB = (246, 244, 236)
RANCH_ROOF: RGB = (110, 70, 52)
STAIN: RGB = (122, 84, 58)
FEED: RGB = (172, 120, 96)


def _mink(
    p: Painter, x: float, y: float, facing: int = 1, standing: bool = False, metre: float = BEAST
) -> None:
    """A mink at (x, y), drawn twice its size (BEAST) so it shows: a long low body 0.45 m long
    lit along its back, short dark legs, a small round head with a white chin and a bushy tail
    held out behind; or sat up on its haunches, looking about."""
    m, f = metre, facing
    _oval_glaze(p, x - 0.3 * m, y - 0.06 * m, x + 0.3 * m, y + 0.07 * m, CAST, 0.3)
    if standing:
        p.blob(x - 0.09 * m, y - 0.36 * m, x + 0.09 * m, y, MINK)
        p.blob(x - 0.07 * m, y - 0.34 * m, x - 0.01 * m, y - 0.12 * m, MINK_SHEEN)
        hx = x + f * 0.03 * m
        p.blob(hx - 0.07 * m, y - 0.48 * m, hx + 0.07 * m, y - 0.34 * m, MINK)
        c = (hx + f * 0.04 * m, y - 0.375 * m)
        p.blob(c[0] - 0.025 * m, c[1] - 0.02 * m, c[0] + 0.025 * m, c[1] + 0.02 * m, CHIN)
        for side in (-0.05, 0.05):
            p.blob(
                hx + side * m - 0.025 * m,
                y - 0.5 * m,
                hx + side * m + 0.025 * m,
                y - 0.45 * m,
                shade(MINK, 0.8),
            )
        _bar(
            p,
            (x - f * 0.06 * m, y - 0.02 * m),
            (x - f * 0.24 * m, y + 0.02 * m),
            0.08 * m,
            shade(MINK, 0.9),
        )
        return
    for dx in (-0.14, 0.13):
        _bar(p, (x + f * dx * m, y), (x + f * dx * m, y - 0.08 * m), 0.04 * m, shade(MINK, 0.7))
    p.blob(x - 0.22 * m, y - 0.17 * m, x + 0.22 * m, y - 0.05 * m, MINK)
    p.blob(x - 0.17 * m, y - 0.17 * m, x + 0.1 * m, y - 0.12 * m, MINK_SHEEN)
    hx = x + f * 0.24 * m
    p.blob(hx - 0.07 * m, y - 0.2 * m, hx + 0.07 * m, y - 0.08 * m, MINK)
    c = (hx + f * 0.05 * m, y - 0.1 * m)
    p.blob(c[0] - 0.03 * m, c[1] - 0.02 * m, c[0] + 0.03 * m, c[1] + 0.02 * m, CHIN)
    p.blob(
        hx - f * 0.02 * m - 0.025 * m,
        y - 0.23 * m,
        hx - f * 0.02 * m + 0.025 * m,
        y - 0.18 * m,
        shade(MINK, 0.8),
    )
    tail = x - f * 0.2 * m
    p.polygon(
        [
            (tail, y - 0.15 * m),
            (tail - f * 0.24 * m, y - 0.1 * m),
            (tail - f * 0.27 * m, y - 0.06 * m),
            (tail, y - 0.08 * m),
        ],
        shade(MINK, 1.1),
    )


def _wire_pens(
    p: Painter, face: Face, long: float, legs: float, rng: random.Random, o: float = 0
) -> None:
    """A row of wire mink pens `long` along a wall's line, raised `legs` on thin posts over the
    shadowed sand: each 0.6 m wide, a box of galvanised mesh with its dark inside and a mink in
    some showing through it, and a nest box of boards with a lid on top of each."""
    high, nest = 0.42, 0.26
    count = int(long / 0.62)
    gap = long / count
    _pane(p, face, 0, long, 0, legs, (70, 66, 56), o - 0.3)
    for k in range(count):
        s0, s1 = k * gap + 0.04, (k + 1) * gap - 0.04
        for s in (s0 + 0.04, s1 - 0.04):
            _rod(p, face, (s, 0), (s, legs), 0.04, (120, 116, 108), o)
        _pane(p, face, s0, s1, legs, legs + high, (46, 42, 40), o)
        if rng.random() < 0.6:
            c = rng.uniform(s0 + 0.16, s1 - 0.16)
            _pane(p, face, c - 0.17, c + 0.17, legs + 0.04, legs + 0.15, MINK_SHEEN, o)
        a = face.at
        p.glaze(
            [a(s0, legs, o), a(s1, legs, o), a(s1, legs + high, o), a(s0, legs + high, o)],
            face.tone(MESH),
            0.55,
        )
        for z in (legs + 0.02, legs + high - 0.02):
            _rod(p, face, (s0, z), (s1, z), 0.035, shade(MESH, 1.15), o)
        _rod(p, face, (s1, legs), (s1, legs + high), 0.03, shade(MESH, 0.8), o)
        _pane(p, face, s0 + 0.04, s1 - 0.04, legs + high, legs + high + nest, NEST, o + 0.08, 0.72)
        _pane(
            p,
            face,
            s0 + 0.02,
            s1 - 0.02,
            legs + high + nest - 0.05,
            legs + high + nest,
            NEST,
            o + 0.12,
            0.9,
        )


def _mink_shed(p: Painter, f: Frame, u: float, v: float, long: float, rng: random.Random) -> None:
    """A mink shed `long` m long and 3.6 m wide, open along its sides: a low roof of dark felt
    on posts over a row of wire pens with their nest boxes along each side and a feeding alley
    between them, its end open on the alley."""
    deep, eave, rise, legs = 3.6, 1.75, 0.9, 0.55
    g = f.moved(u, v)
    _cast(p, f, (u, u + long, v, v + deep), eave + rise * 0.5, 0.35)
    a = g.at
    p.polygon([a(0, 0.95), a(long, 0.95), a(long, deep - 1.0), a(0, deep - 1.0)], shade(SAND, 0.68))
    front_row = Face(g, 0, 0.92, True)
    _wire_pens(p, front_row, long, legs, rng, 0.82)
    posts = [0.08 + (long - 0.16) * k / round(long / 3) for k in range(round(long / 3) + 1)]
    lit = Face(g, 0, 0, True)
    for s in posts:
        _rod(p, lit, (s, 0), (s, eave), 0.14, SHED_WOOD)
    end = Face(g, long, 0, False)
    _pane(p, end, 0.95, deep - 0.95, 0, eave, (52, 48, 44))
    _pane(p, end, 0.95, deep - 0.95, 0, 0.12, shade(SAND, 0.6))
    for s0, s1 in ((0.12, 0.9), (deep - 0.9, deep - 0.12)):
        _pane(p, end, s0, s1, legs, legs + 0.42, (90, 88, 86))
        _pane(p, end, s0, s1, legs + 0.42, legs + 0.68, NEST, k=0.75)
    for s in (0.08, deep - 0.08):
        _rod(p, end, (s, 0), (s, eave), 0.14, SHED_WOOD)
    overhang = 0.3
    p.glaze([a(0, 0, eave), a(long, 0, eave), a(long, 0, 0.9), a(0, 0, 0.9)], CAST, 0.3)

    def gable(wall: Wall) -> None:
        s = 0.15
        while s < deep - 0.1:
            _rod(p, end, (s, eave), (s, wall.top(s) - 0.04), 0.03, shade(SHED_WOOD, 0.7))
            s += 0.24

    _gable_roof(
        p,
        g,
        long,
        deep,
        eave,
        rise,
        FELT,
        "seam",
        SHED_WOOD,
        rng,
        eave=overhang,
        verge=0.3,
        dress_gable=gable,
        board=SHED_WOOD,
    )


def _ranch_house(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """The rancher's house 8 by 6.5 m: a storey and a half of cream weatherboards on a stone
    footing, white corner boards and window frames, a brown-stained door under a little hood,
    a plastered chimney stack and a roof of brown shingles."""
    long, deep, high, rise = 7.5, 6.5, 3.9, 3.3
    g = f.moved(u, v)
    _cast(p, g, (0, long, 0, deep), high + rise * 0.6)
    lit, side = _hall(p, g, (0, long, 0, deep), 0, high, CREAM_BOARDS)
    for face, width in ((lit, long), (side, deep)):
        _boarding(p, Wall(face, width, high), 0.5, high, CREAM_BOARDS, rng)
        _pane(p, face, 0, width, 0, 0.5, (150, 144, 132))
        for s0, s1 in ((0, 0.18), (width - 0.18, width)):
            _pane(p, face, s0, s1, 0.5, high, WHITE_TRIM)
    for s in (1.2, 2.9, 6.3):
        _casement(p, lit, s, 1.2, 2.6, 0.9, CREAM_BOARDS, WHITE_TRIM, bars="sash", shutters=STAIN)
    _door(p, lit, 4.6, 1.0, 0.5, 2.15, CREAM_BOARDS, STAIN, WHITE_TRIM, planks=True)
    _hall(p, g, (3.8, 5.4, -0.9, 0), 0, 0.5, (170, 162, 150), (186, 178, 166))
    _casement(
        p, side, deep / 2, 1.2, 2.6, 0.9, CREAM_BOARDS, WHITE_TRIM, bars="sash", shutters=STAIN
    )
    end = Face(g, long, 0, False)

    def gable(wall: Wall) -> None:
        _boarding(p, wall, high, wall.apex or high, CREAM_BOARDS, rng)
        _casement(
            p, end, deep / 2, high + 0.6, high + 1.7, 0.8, CREAM_BOARDS, WHITE_TRIM, bars="sash"
        )

    roof = _gable_roof(
        p,
        g,
        long,
        deep,
        high,
        rise,
        RANCH_ROOF,
        "plain",
        CREAM_BOARDS,
        rng,
        eave=0.4,
        verge=0.3,
        dress_gable=gable,
        board=WHITE_TRIM,
    )
    _stack(
        p,
        g,
        roof,
        (2.2, 2.8, deep / 2 - 0.3, deep / 2 + 0.3),
        high + rise + 0.8,
        (214, 206, 190),
        cap=(150, 144, 132),
        courses=False,
    )


def _feed_house(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """The feed house 5.5 by 4.5 m where the mink's fish and meat are minced and mixed: walls
    of brown-stained boards and battens, double doors, a stovepipe from its boiler and a roof
    of rusty iron, with fish barrels standing by it."""
    long, deep, high, rise = 5.5, 4.5, 3.0, 1.6
    g = f.moved(u, v)
    _cast(p, g, (0, long, 0, deep), high + rise * 0.6)
    lit, side = _hall(p, g, (0, long, 0, deep), 0, high, STAIN)
    for face, width in ((lit, long), (side, deep)):
        s = 0.2
        while s < width - 0.1:
            _rod(p, face, (s, 0.05), (s, high - 0.05), 0.05, shade(STAIN, 0.72))
            s += 0.4
    _pane(p, lit, 1.6, 3.4, 0, 2.4, shade(STAIN, 0.9))
    _rod(p, lit, (2.5, 0), (2.5, 2.4), 0.05, shade(STAIN, 0.6))
    for s0, s1 in ((1.65, 2.45), (2.55, 3.35)):
        _rod(p, lit, (s0, 0.15), (s1, 2.25), 0.07, shade(STAIN, 1.12))
    _casement(p, lit, 4.5, 1.2, 2.1, 0.7, STAIN, WHITE_TRIM, bars="cross")
    end = Face(g, long, 0, False)

    def gable(_: Wall) -> None:
        _pane(p, end, deep / 2 - 0.4, deep / 2 + 0.4, high + 0.1, high + 0.9, (70, 52, 40))

    roof = _gable_roof(
        p,
        g,
        long,
        deep,
        high,
        rise,
        RUST_IRON,
        "seam",
        STAIN,
        rng,
        eave=0.35,
        verge=0.25,
        dress_gable=gable,
        board=STAIN,
    )
    px, py = g.at(1.2, deep / 2 + 0.4, roof.height(1.2, deep / 2 + 0.4))
    _bar(p, (px, py), (px, py - 1.4 * M), 0.18 * M, (70, 70, 74))
    _bar(p, (px - 0.15 * M, py - 1.4 * M), (px + 0.15 * M, py - 1.4 * M), 0.12 * M, (70, 70, 74))
    for du, dv in ((5.9, 0.6), (6.5, 1.2), (6.0, 1.6)):
        x, y = g.at(du, dv)
        _turned(
            p,
            x,
            y,
            [(0, 0.3 * M), (0.45 * M, 0.34 * M), (0.9 * M, 0.3 * M)],
            (150, 104, 62),
            (92, 110, 118),
        )


def _feed_cart(p: Painter, f: Frame, u: float, v: float) -> None:
    """The feed cart pushed along the pens at feeding time: a galvanised tub heaped with minced
    fish and meat on two iron wheels, with its handles."""
    x, y = f.at(u, v)
    _oval_glaze(p, x - 0.7 * M, y - 0.25 * M, x + 1.1 * M, y + 0.35 * M, CAST, 0.3)
    _turned(p, x, y - 0.35 * M, [(0, 0.38 * M), (0.55 * M, 0.5 * M)], (176, 180, 184), FEED)
    for dx in (-0.45, 0.45):
        p.ellipse(
            x + dx * M - 0.22 * M, y - 0.42 * M, x + dx * M + 0.22 * M, y + 0.02 * M, (60, 56, 52)
        )
    _bar(p, (x + 0.4 * M, y - 0.85 * M), (x + 1.3 * M, y - 0.55 * M), 0.08 * M, (150, 112, 70))


# The cocoa fazenda ---------------------------------------------------------------------------

LIMEWASH: RGB = (242, 238, 228)
CHOCOLATE: RGB = (98, 56, 40)
# The colours of the fazenda: boards as brown as milk chocolate in a frame as black as the bitter,
# a roof between the two and a door as yellow as a ripe pod.
MILK_CHOCOLATE: RGB = (134, 86, 60)
BITTER: RGB = (48, 36, 32)
COCOA_TILE: RGB = (78, 54, 46)
POD_YELLOW: RGB = (224, 172, 60)
CREAM: RGB = (236, 222, 192)
PLANK_FLOOR: RGB = (150, 106, 74)
BEANS: RGB = (122, 70, 50)
DECK: RGB = (164, 128, 90)
ZINC: RGB = (178, 182, 186)
JUTE: RGB = (184, 154, 104)
COCOA_BARK: RGB = (118, 104, 88)
LICHEN: RGB = (176, 178, 156)
GLOSSY: tuple[RGB, RGB, RGB] = ((30, 66, 34), (46, 94, 44), (82, 132, 62))
FLUSH: RGB = (122, 104, 62)
PODS: tuple[RGB, ...] = (
    (236, 192, 58),
    (224, 128, 40),
    (190, 54, 40),
    (128, 42, 48),
    (132, 160, 60),
)
CANOPY: tuple[RGB, RGB, RGB] = ((40, 74, 38), (60, 102, 48), (98, 140, 70))


def _hip_roof(
    p: Painter,
    f: Frame,
    long: float,
    deep: float,
    high: float,
    rise: float,
    roof: RGB,
    cover: str,
    rng: random.Random,
    eave: float = 0.5,
) -> Roof:
    """A hipped roof over a block `long` by `deep` with walls `high`, its ridge `rise` over them
    along the lit wall and its four planes pitched alike, overhanging `eave` all round, capped
    along its ridge and hips."""
    k = rise / (deep / 2)
    inset = deep / 2
    ze = high - eave * k
    run, reach, wide = long + 2 * eave, deep / 2 + eave, deep + 2 * eave
    hips = ((0.0, 0.0), (inset + eave, reach), (run - inset - eave, reach), (run, 0.0))
    ends = ((0.0, 0.0), (reach, inset + eave), (wide, 0.0))
    front = Slope((-eave, -eave, ze), (1, 0), (0, 1), k, run, hips)
    back = Slope((long + eave, deep + eave, ze), (-1, 0), (0, -1), k, run, hips)
    right = Slope((long + eave, -eave, ze), (0, 1), (-1, 0), k, wide, ends)
    _roof_plane(p, f, back, shade(roof, 0.62), cover, rng)
    _roof_plane(p, f, right, shade(roof, 0.8), cover, rng)
    _roof_plane(p, f, front, roof, cover, rng)
    _caps(p, f, right, shade(roof, 0.82))
    _caps(p, f, front, shade(roof, 0.88))
    _band(p, f, [front.spot(0, 0), front.spot(run, 0)], 0.16, shade(BITTER, 1.2))
    _band(p, f, [right.spot(0, 0), right.spot(wide, 0)], 0.16, shade(BITTER, 1.2 * SHADED))
    return Roof((front, back, right))


def _fazenda(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """The fazenda's house 11 by 7.5 m, one tall storey on a raised floor: boards stained chocolate
    brown in a frame tarred black on a black plinth, tall cream windows behind black shutters folded
    back, a door as yellow as a ripe pod up a flight of steps, a hipped roof of dark brown tiles,
    and a veranda along its front on black posts, a striped hammock slung across it."""
    long, deep, high, rise, floor = 11.0, 7.5, 5.0, 2.5, 0.8
    g = f.moved(u, v)
    _cast(p, g, (0, long, -2.2, deep), high + rise * 0.6)
    lit, side = _hall(p, g, (0, long, 0, deep), 0, high, MILK_CHOCOLATE)
    for face, width in ((lit, long), (side, deep)):
        _boarding(p, Wall(face, width, high), floor, high, MILK_CHOCOLATE, rng)
        _pane(p, face, 0, width, 0, floor, BITTER)
        _pane(p, face, 0, width, floor - 0.08, floor, shade(BITTER, 1.7))
        posts = [k * width / round(width / 2.2) for k in range(round(width / 2.2) + 1)]
        for s in posts:
            _pane(p, face, max(s - 0.14, 0), min(s + 0.14, width), floor, high, BITTER)
        _pane(p, face, 0, width, high - 0.35, high, BITTER)
    for s in (1.3, 3.2, 7.8, 9.7):
        _casement(
            p,
            lit,
            s,
            floor + 0.5,
            floor + 2.9,
            1.0,
            MILK_CHOCOLATE,
            CREAM,
            bars="transom",
            shutters=BITTER,
        )
    _door(p, lit, 5.5, 1.4, floor, 2.9, MILK_CHOCOLATE, POD_YELLOW, CREAM, planks=True)
    for s in (1.8, 5.7):
        _casement(
            p,
            side,
            s,
            floor + 0.5,
            floor + 2.9,
            1.0,
            MILK_CHOCOLATE,
            CREAM,
            bars="transom",
            shutters=BITTER,
        )
    _varanda(p, g, lit, long, floor, rng)
    _hip_roof(p, g, long, deep, high, rise, COCOA_TILE, "pantile", rng, eave=0.55)


def _varanda(
    p: Painter, f: Frame, face: Face, long: float, floor: float, rng: random.Random
) -> None:
    """A veranda 2.2 m deep along a wall: a plank floor on a black base, steps to the door, a
    black railing of turned balusters between black posts, a striped hammock slung between two of
    them and a lean-to roof of dark brown tiles."""
    out, top = 1.8, 4.4
    s0, s1 = 0.0, long
    _hall(p, f, face.jut(s0, s1, out), 0, floor, shade(BITTER, 1.15), PLANK_FLOOR)
    for k in range(1, 6):
        o = out * k / 6
        _bar(p, face.at(s0, floor, o), face.at(s1, floor, o), 0.03 * M, shade(PLANK_FLOOR, 0.8))
    door = 5.5
    for k in range(4):
        reach = out + 0.3 * (4 - k)
        u0, u1, _, _ = face.jut(door - 0.85, door + 0.85, 0)
        _hall(
            p,
            f,
            (u0, u1, -reach, -out + 0.02),
            0,
            floor * (k + 1) / 4,
            shade(PLANK_FLOOR, 0.8),
            shade(PLANK_FLOOR, 1.1),
        )
    posts = [s0 + 0.15, 2.25, door - 0.95, door + 0.95, 8.75, s1 - 0.15]
    o = out - 0.15
    stripes = ((206, 60, 48), (240, 196, 72), (60, 120, 160), (236, 232, 222))
    a, b = posts[3] + 0.2, posts[4] - 0.2
    for k in range(4):
        sag = [
            (a + (b - a) * i / 10, floor + 2.0 - 0.9 * math.sin(math.pi * i / 10) - 0.11 * k)
            for i in range(11)
        ]
        for (sa, za), (sb, zb) in pairwise(sag):
            _rod(p, face, (sa, za), (sb, zb), 0.13, stripes[k], 0.7)
    for pa, pb in pairwise(posts):
        if pa < door < pb:
            continue
        x = pa + 0.3
        while x < pb - 0.15:
            _rod(p, face, (x, floor), (x, floor + 0.6), 0.06, BITTER, o)
            x += 0.36
        _rod(p, face, (pa, floor + 0.62), (pb, floor + 0.62), 0.1, shade(BITTER, 1.5), o)
        _rod(p, face, (pa, floor + 0.06), (pb, floor + 0.06), 0.08, BITTER, o)
    for x in posts:
        _rod(p, face, (x, floor), (x, top - 0.5), 0.22, shade(BITTER, 1.2), o)
    pitch = 0.2
    lean = Slope(
        (s0 - 0.3, -out - 0.3, top - pitch * (out + 0.3)),
        (1, 0),
        (0, 1),
        pitch,
        s1 - s0 + 0.6,
        ((0.0, out + 0.3), (s1 - s0 + 0.6, out + 0.3)),
    )
    _roof_plane(p, f, lean, shade(COCOA_TILE, 1.08), "pantile", rng)
    _band(p, f, [lean.spot(0, 0), lean.spot(lean.length, 0)], 0.18, shade(BITTER, 1.2))
    end = Face(f, s1 + 0.3, 0, False)
    p.polygon(
        [
            end.at(0, top),
            end.at(-out - 0.3, top - pitch * (out + 0.3)),
            end.at(-out - 0.3, top - pitch * (out + 0.3) - 0.18),
            end.at(0, top - 0.18),
        ],
        shade(BITTER, 0.9),
    )


def _beans(
    p: Painter, f: Frame, ground: tuple[float, float, float, float], z: float, rng: random.Random
) -> None:
    """Cocoa beans spread out to dry over a floor `z` high: a reddish-brown layer raked into
    ridges, each lit along its top, with a wooden rake left lying on it."""
    u0, u1, v0, v1 = ground
    a = f.at
    p.polygon([a(u0, v0, z), a(u1, v0, z), a(u1, v1, z), a(u0, v1, z)], BEANS)
    v = v0 + 0.25
    while v < v1 - 0.1:
        _bar(p, a(u0 + 0.1, v, z + 0.03), a(u1 - 0.1, v, z + 0.03), 0.1 * M, shade(BEANS, 1.22))
        _bar(p, a(u0 + 0.1, v + 0.12, z), a(u1 - 0.1, v + 0.12, z), 0.06 * M, shade(BEANS, 0.78))
        v += 0.38
    for _ in range(int((u1 - u0) * (v1 - v0) * 3)):
        x, y = a(rng.uniform(u0 + 0.1, u1 - 0.1), rng.uniform(v0 + 0.1, v1 - 0.1), z + 0.02)
        r = 0.06 * M
        p.blob(x - r, y - r * 0.6, x + r, y + r * 0.6, shade(BEANS, rng.choice((0.8, 1.15, 1.3))))
    ru, rv = u0 + (u1 - u0) * 0.62, v0 + (v1 - v0) * 0.4
    _bar(p, a(ru, rv - 0.5, z + 0.08), a(ru, rv + 0.5, z + 0.08), 0.1 * M, (196, 170, 120))
    _bar(p, a(ru, rv, z + 0.08), a(ru + 1.8, rv - 0.2, z + 0.25), 0.07 * M, (176, 146, 100))


def _sliding_roof(
    p: Painter,
    f: Frame,
    u: float,
    v0: float,
    v1: float,
    long: float,
    base: float,
    rng: random.Random,
) -> None:
    """The roof of a drying platform, a gable of zinc sheets 2.3 m over its floor on a light
    timber frame with little iron wheels that run on the rails, from `u` along them."""
    deep = v1 - v0
    g = Frame(*f.at(u, v0, base), f.turn)
    eave, rise = 2.3, 1.0
    lit = Face(g, 0, 0, True)
    end = Face(g, long, 0, False)
    for face, width in ((lit, long), (end, deep)):
        for s in (0.1, width / 2, width - 0.1) if face is lit else (0.1, width - 0.1):
            _rod(p, face, (s, 0.12), (s, eave), 0.12, shade(DECK, 0.95))
        _rod(p, face, (0, eave - 0.1), (width, eave - 0.1), 0.12, shade(DECK, 0.9))
    for s in (0.3, long - 0.3):
        x, y = lit.at(s, 0.1)
        p.ellipse(x - 0.14 * M, y - 0.14 * M, x + 0.14 * M, y + 0.14 * M, (60, 58, 58))
    _gable_roof(
        p,
        g,
        long,
        deep,
        eave,
        rise,
        ZINC,
        "seam",
        shade(DECK, 0.9),
        rng,
        eave=0.35,
        verge=0.3,
        board=shade(DECK, 0.8),
    )


def _barcaca(p: Painter, f: Frame, u: float, v: float, rng: random.Random, rolled: float) -> None:
    """A barcaca, the platform where the cocoa beans dry in the sun: a floor of boards 7 by 4 m
    raised 1 m on posts and edged with a rim, rails running on along both its sides on trestles
    to 7 m past its end, and its roof on wheels, rolled `rolled` metres back along them off the
    beans to let the sun at them."""
    long, deep, base = 7.0, 4.0, 1.0
    g = f.moved(u, v)
    _cast(p, g, (-long, long, 0, deep), base + 2.5 * (rolled < long), 0.2)
    rails = (0.25, deep - 0.25)
    for rv in rails:
        for k in range(4):
            s = -long + 0.4 + k * (long - 0.8) / 3
            x, y = g.at(s, rv)
            _bar(p, (x, y), (x, y - (base - 0.05) * M), 0.14 * M, shade(DECK, 0.8))
    rail_far = rails[1]
    _bar(p, g.at(-long, rail_far, base), g.at(0.2, rail_far, base), 0.08 * M, (88, 86, 86))
    if rolled > 0:
        _sliding_roof(p, g, -rolled, 0, deep, long, base, rng)
    lit, side = _hall(p, g, (0, long, 0, deep), 0, base, shade(DECK, 0.85), shade(DECK, 0.9))
    for face, width in ((lit, long), (side, deep)):
        s = 0.2
        while s < width:
            _rod(p, face, (s, 0), (s, base - 0.15), 0.14, shade(DECK, 0.7))
            s += 1.6
        _pane(p, face, 0, width, base - 0.2, base, DECK)
    _beans(p, g, (0.15, long - 0.15, 0.15, deep - 0.15), base + 0.02, rng)
    for face, width in ((lit, long), (side, deep)):
        _pane(p, face, 0, width, base, base + 0.18, shade(DECK, 1.08))
    _bar(p, g.at(-long, rails[0], base), g.at(0.2, rails[0], base), 0.08 * M, (88, 86, 86))
    if rolled < long:
        _sliding_roof(p, g, -rolled, 0, deep, long, base, rng)


def _sliding_roof_back(
    p: Painter,
    f: Frame,
    v: float,
    u0: float,
    u1: float,
    long: float,
    base: float,
    rng: random.Random,
) -> None:
    """_sliding_roof for a platform whose rails run back along v: its gable at its near end, its
    wheels along its side, from `v` back along them."""
    deep = u1 - u0
    g = Frame(*f.at(u0, v, base), f.turn)
    eave, rise = 2.3, 1.0
    end = Face(g, 0, 0, True)
    side = Face(g, deep, 0, False)
    for face, width in ((side, long), (end, deep)):
        for s in (0.1, width / 2, width - 0.1) if face is side else (0.1, width - 0.1):
            _rod(p, face, (s, 0.12), (s, eave), 0.12, shade(DECK, 0.95))
        _rod(p, face, (0, eave - 0.1), (width, eave - 0.1), 0.12, shade(DECK, 0.9))
    for s in (0.3, long - 0.3):
        x, y = side.at(s, 0.1)
        p.ellipse(x - 0.14 * M, y - 0.14 * M, x + 0.14 * M, y + 0.14 * M, (60, 58, 58))
    _end_on_roof(
        p,
        g,
        deep,
        long,
        eave,
        rise,
        ZINC,
        "seam",
        shade(DECK, 0.9),
        rng,
        eave=0.35,
        verge=0.3,
        board=shade(DECK, 0.8),
    )


def _barcaca_back(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """A barcaca whose floor of boards 4 by 6 m and rails run back along v, so it can stand along
    the far edge of a yard: its rails running on to 6 m past its back end on trestles, and its
    roof on wheels rolled back along them off the beans to let the sun at them."""
    long, deep, base = 6.0, 4.0, 1.0
    g = f.moved(u, v)
    _cast(p, g, (0, deep, 0, 2 * long), base + 2.5, 0.2)
    rails = (0.25, deep - 0.25)
    for ru in rails:
        for k in range(4):
            s = long + 0.4 + k * (long - 0.8) / 3
            x, y = g.at(ru, s)
            _bar(p, (x, y), (x, y - (base - 0.05) * M), 0.14 * M, shade(DECK, 0.8))
    _bar(
        p, g.at(rails[0], long - 0.2, base), g.at(rails[0], 2 * long, base), 0.08 * M, (88, 86, 86)
    )
    _sliding_roof_back(p, g, long + 0.2, 0, deep, long, base, rng)
    end, side = _hall(p, g, (0, deep, 0, long), 0, base, shade(DECK, 0.85), shade(DECK, 0.9))
    for face, width in ((end, deep), (side, long)):
        s = 0.2
        while s < width:
            _rod(p, face, (s, 0), (s, base - 0.15), 0.14, shade(DECK, 0.7))
            s += 1.6
        _pane(p, face, 0, width, base - 0.2, base, DECK)
    _beans(p, g, (0.15, deep - 0.15, 0.15, long - 0.15), base + 0.02, rng)
    for face, width in ((end, deep), (side, long)):
        _pane(p, face, 0, width, base, base + 0.18, shade(DECK, 1.08))
    _bar(
        p, g.at(rails[1], long - 0.2, base), g.at(rails[1], 2 * long, base), 0.08 * M, (88, 86, 86)
    )


def _sacks(p: Painter, f: Frame, spots: list[tuple[float, float]]) -> None:
    """Jute sacks of dried cocoa standing on the ground at `spots`, tied at their necks."""
    for u, v in sorted(spots, key=lambda s: s[0] - s[1]):
        x, y = f.at(u, v)
        h, w = 0.95 * M, 0.34 * M
        p.ellipse(x - w, y - h, x + w, y, JUTE)
        p.blob(x - w * 0.7, y - h * 0.9, x - w * 0.1, y - h * 0.35, shade(JUTE, 1.12))
        p.blob(x - w * 0.35, y - h * 1.12, x + w * 0.35, y - h * 0.88, shade(JUTE, 0.85))
        _bar(
            p,
            (x - w * 0.8, y - h * 0.55),
            (x + w * 0.8, y - h * 0.5),
            0.05 * M,
            shade(CHOCOLATE, 1.2),
        )


def _foliage(
    p: Painter,
    x: float,
    y: float,
    rx: float,
    ry: float,
    tones: tuple[RGB, RGB, RGB],
    leaf: float,
    rng: random.Random,
    count: int,
    flush: RGB | None = None,
) -> None:
    """A crown of leaves round (x, y), `rx` by `ry` units, built of lumpy clumps of leaves
    `leaf` units long, back to front: each clump dark at its heart and underneath, its leaves
    lit on the crown's upper left, some drooping from its lower rim, and young leaves of `flush`
    among its top."""
    dark, mid, light = tones
    lobes = []
    for _ in range(max(4, count // 14)):
        t = rng.uniform(0, 2 * math.pi)
        r = math.sqrt(rng.uniform(0.0, 1.0)) * 0.62
        lr = rng.uniform(0.34, 0.5)
        lobes.append((x + rx * r * math.cos(t), y + ry * r * math.sin(t), rx * lr, ry * lr * 1.3))
    lobes.append((x, y, rx * 0.55, ry * 0.6))
    for lx, ly, lrx, lry in sorted(lobes, key=lambda b: b[1] + b[3]):
        p.blob(lx - lrx, ly - lry, lx + lrx, ly + lry, shade(dark, 0.8))
        per = max(6, int(count * (lrx * lry) / (rx * ry) * 1.6))
        spots = []
        for _ in range(per):
            t = rng.uniform(0, 2 * math.pi)
            r = math.sqrt(rng.uniform(0, 1))
            spots.append((lx + lrx * r * math.cos(t), ly + lry * r * math.sin(t)))
        for sx, sy in sorted(spots, key=lambda s: s[1]):
            lit = (
                -(sx - x) / rx * 0.45
                - (sy - y) / ry * 0.55
                - (sy - ly) / lry * 0.45
                + rng.uniform(-0.2, 0.2)
            )
            colour = light if lit > 0.5 else mid if lit > -0.15 else dark
            if flush is not None and sy < y - ry * 0.45 and rng.random() < 0.18:
                colour = flush
            angle = rng.uniform(0.5, math.pi - 0.5)
            side = rng.choice((-1, 1))
            tip = (sx + leaf * math.cos(angle) * side, sy + leaf * math.sin(angle) * 0.9)
            w = leaf * 0.36
            p.polygon([(sx - w * 0.5, sy - w * 0.3), tip, (sx + w * 0.5, sy)], shade(colour, 0.9))
            p.blob(sx - leaf * 0.4, sy - leaf * 0.28, sx + leaf * 0.4, sy + leaf * 0.28, colour)
        for _ in range(3):
            t = rng.uniform(0.15, math.pi - 0.15)
            sx, sy = lx + lrx * 0.9 * math.cos(t), ly + lry * 0.85 * math.sin(t)
            p.polygon(
                [
                    (sx - leaf * 0.18, sy - leaf * 0.1),
                    (sx + leaf * 0.12, sy + leaf * 1.1),
                    (sx + leaf * 0.2, sy - leaf * 0.05),
                ],
                shade(dark, 1.05),
            )


def _pod(p: Painter, x: float, y: float, colour: RGB, lean: float) -> None:
    """A cocoa pod hanging from a short stalk at (x, y) on a trunk or bough, drawn twice its
    size so it shows: a long ribbed rugby ball of `colour`, lit on its left."""
    long, half = 0.5 * M, 0.17 * M
    cx, cy = x + lean * 0.12 * M, y + long * 0.55
    _bar(p, (x, y), (cx, cy - long * 0.45), 0.05 * M, (96, 110, 52))
    points = []
    for i in range(14):
        t = 2 * math.pi * i / 14
        px, py = half * math.cos(t), long / 2 * math.sin(t)
        points.append((cx + px + lean * 0.3 * py, cy + py))
    p.polygon(points, colour, shade(colour, 0.6))
    p.polygon(
        [
            (cx - half * 0.7, cy - long * 0.25),
            (cx - half * 0.2, cy - long * 0.42),
            (cx - half * 0.05, cy + long * 0.2),
            (cx - half * 0.6, cy + long * 0.1),
        ],
        shade(colour, 1.22),
    )
    _bar(
        p,
        (cx + half * 0.3, cy - long * 0.38),
        (cx + half * 0.25, cy + long * 0.4),
        0.03 * M,
        shade(colour, 0.72),
    )


def _cocoa_tree(p: Painter, x: float, y: float, tall: float, rng: random.Random) -> None:
    """A cocoa tree `tall` metres high standing on (x, y): a grey trunk blotched with lichen
    that forks low into three or four spreading boughs under a broad, drooping crown of big
    glossy leaves, flushed red where they are young, and pods in yellow, orange, red and green,
    drawn twice their size, hanging straight from the trunk and the boughs, which is where
    cocoa bears its fruit."""
    m = M
    _oval_glaze(
        p,
        x - 0.5 * tall * m,
        y - 0.18 * tall * m,
        x + 0.62 * tall * m,
        y + 0.2 * tall * m,
        CAST,
        0.28,
    )
    fork = 0.3 * tall * m
    _bar(p, (x, y + 0.05 * m), (x + 0.05 * m, y - fork), 0.28 * m, COCOA_BARK)
    _bar(p, (x - 0.08 * m, y), (x - 0.04 * m, y - fork), 0.08 * m, shade(COCOA_BARK, 1.22))
    for _ in range(3):
        ly = y - rng.uniform(0.1, 0.9) * fork
        p.blob(x - 0.12 * m, ly - 0.06 * m, x + 0.05 * m, ly + 0.07 * m, LICHEN)
    boughs = [(-0.32, 0.52), (-0.1, 0.66), (0.12, 0.64), (0.34, 0.5)]
    tops = []
    for dx, up in boughs:
        top = (x + dx * tall * m * rng.uniform(0.9, 1.1), y - up * tall * m)
        mid = ((x + top[0]) / 2 + dx * 0.4 * m, (y - fork + top[1]) / 2 + 0.2 * m)
        _bar(p, (x + 0.05 * m, y - fork), mid, 0.18 * m, COCOA_BARK)
        _bar(p, mid, top, 0.12 * m, COCOA_BARK)
        tops.append(mid)
    _foliage(
        p,
        x + 0.04 * tall * m,
        y - 0.66 * tall * m,
        0.5 * tall * m,
        0.28 * tall * m,
        GLOSSY,
        0.42 * m,
        rng,
        int(tall * 16),
        FLUSH if rng.random() < 0.5 else None,
    )
    spots = [
        (-0.15, 0.06, -1),
        (0.16, 0.16, 1),
        (-0.15, 0.28, -1),
        (0.16, 0.4, 1),
        (-0.15, 0.52, -1),
        (0.16, 0.64, 1),
        (-0.15, 0.76, -1),
        (0.16, 0.88, 1),
    ]
    for k, (dx, t, lean) in enumerate(spots):
        if rng.random() < 0.9:
            colour = PODS[(k * 2 + rng.randint(0, 4)) % len(PODS)]
            _pod(p, x + dx * m, y - t * fork - 0.15 * m, colour, lean)
    for mid in tops:
        if rng.random() < 0.85:
            _pod(
                p,
                mid[0],
                mid[1] + 0.1 * m,
                PODS[rng.randint(0, len(PODS) - 1)],
                1 if mid[0] > x else -1,
            )


def _shade_tree(p: Painter, x: float, y: float, tall: float, rng: random.Random) -> None:
    """A tall shade tree of the old forest left standing over the cocoa, `tall` metres high: a
    pale buttressed bole that parts into great limbs, each holding up a billow of leaves, the
    lot a broad high crown."""
    m = M
    _oval_glaze(
        p,
        x - 0.3 * tall * m,
        y - 0.1 * tall * m,
        x + 0.45 * tall * m,
        y + 0.12 * tall * m,
        CAST,
        0.3,
    )
    bark = (170, 162, 148)
    bole = 0.46 * tall * m
    p.polygon(
        [
            (x - 0.9 * m, y + 0.15 * m),
            (x - 0.3 * m, y - 1.4 * m),
            (x - 0.3 * m, y - bole),
            (x + 0.3 * m, y - bole),
            (x + 0.35 * m, y - 1.4 * m),
            (x + 1.0 * m, y + 0.2 * m),
        ],
        bark,
    )
    p.polygon(
        [
            (x + 0.05 * m, y + 0.18 * m),
            (x + 0.1 * m, y - bole),
            (x + 0.3 * m, y - bole),
            (x + 0.35 * m, y - 1.4 * m),
            (x + 1.0 * m, y + 0.2 * m),
        ],
        shade(bark, 0.78),
    )
    _bar(p, (x - 0.18 * m, y - 0.3 * m), (x - 0.15 * m, y - bole), 0.1 * m, shade(bark, 1.15))
    crowns = [
        (-0.28, 0.74, 0.2),
        (0.3, 0.72, 0.2),
        (-0.08, 0.9, 0.26),
        (0.12, 0.8, 0.22),
        (-0.02, 0.66, 0.18),
    ]
    for dx, up, _ in crowns:
        _bar(
            p,
            (x, y - bole),
            (x + dx * tall * m, y - (up - 0.06) * tall * m),
            0.3 * m,
            shade(bark, 0.95),
        )
    for dx, up, r in sorted(crowns, key=lambda c: -c[1]):
        _foliage(
            p,
            x + dx * tall * m,
            y - up * tall * m,
            r * tall * m,
            r * 0.5 * tall * m,
            CANOPY,
            0.5 * m,
            rng,
            int(tall * 5),
        )


def cocoa_plantation() -> Sprite:
    """A cocoa fazenda in the tropics round a yard open to its trees: in the corner a house of
    chocolate-brown boards framed in black under a hipped roof of dark tiles, its door the yellow
    of a ripe pod, with a veranda along its front and a hammock slung across it; along the other
    edge a barcaca, the platform of boards where the beans dry, its
    roof rolled back along its rails off a floor of reddish-brown beans raked in ridges; jute
    sacks of cocoa by the steps, and cocoa trees with yellow, orange and red pods hanging from
    their trunks, a tall shade tree beyond the house."""
    rng = random.Random(5)
    p = Painter(52, 46, (26, 32))
    f = SITE
    trodden = ((-3, 10), (2, 10.5), (4, 12.5), (2, 15.3), (-2, 15.3), (-4, 12.5))
    grounds.lay_ground(p, f, [yard(x, y) for x, y in trodden], "earth", fray=0.7, seed=5)
    _barcaca_back(p, standing(left_wing(12.0, clear_of(9.7) + 1.0), LEFT_WING), 0, 0, rng)
    _fazenda(p, f, *right_wing(7.5), rng)
    _cocoa_tree(p, *f.at(*by_left(9.0, 3.0)), 7.0, rng)
    _shade_tree(p, *f.at(*by_right(13.0, 3.0)), 15.0, rng)
    _sacks(p, f, [by_right(a, i) for a, i in ((5.6, 10.4), (6.2, 10.8), (6.8, 10.3), (6.1, 11.4))])
    return p.sprite()
