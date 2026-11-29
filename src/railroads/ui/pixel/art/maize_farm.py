"""The maize farmstead of the Corn Belt, built like a model on a layout and measured in metres by
the house (parts.METRE), standing at the back of its field (railroads.ui.building_spots): a
two-storey clapboard farmhouse with a porch and a Gothic cross gable, a long slatted corn crib on
piers full of golden cobs, a round crib heaped over its top with cobs, a windmill pump over its
stock tank, a red wagon heaped with cobs and a few rows of standing maize with a scarecrow. Over
one maize field in EASTER_EGG_ODDS (railroads.ui.building_spots) a flying saucer hovers."""

import itertools
import math
import random

from railroads.ui.pixel.art.homes import (
    SHADED,
    Face,
    Frame,
    Roof,
    Slope,
    Wall,
    _boarding,
    _caps,
    _casement,
    _gutter,
    _hall,
    _ledge,
    _pane,
    _rod,
    _roof_plane,
    _shadow,
    _strip,
    _verge_shadow,
)
from railroads.ui.pixel.art.homes import _band as _fascia
from railroads.ui.pixel.art.homes import _door as _front_door
from railroads.ui.pixel.art.homes import _stack as _chimney_stack
from railroads.ui.pixel.art.painter import BRICK, RGB, WINDOW, Painter, Point, Sprite, shade
from railroads.ui.pixel.art.parts import METRE, _bar, _turned

M = METRE

# The ground of the maize farmstead in metres: `u` along the lit walls, `v` back along the shaded
# ones, its spot at the back of the field at (0, 0).
MAIZE_SITE = Frame(0, 0)

CLAPBOARD: RGB = (234, 220, 168)
WHITE_TRIM: RGB = (248, 246, 238)
SHUTTER: RGB = (58, 96, 58)
SHINGLE: RGB = (92, 96, 90)
PORCH_ROOF: RGB = (74, 106, 74)
PORCH_DECK: RGB = (150, 150, 140)
FOUNDATION: RGB = (150, 92, 70)
COB: RGB = (232, 176, 44)
CRIB_SLAT: RGB = (170, 154, 124)
CRIB_TIN: RGB = (166, 170, 174)
PIER: RGB = (178, 174, 164)
LATH: RGB = (140, 120, 96)
MAIZE_STALK: RGB = (88, 132, 54)
MAIZE_LEAF: RGB = (66, 124, 46)
TASSEL: RGB = (224, 206, 132)
HUSK: RGB = (190, 200, 120)
SILK: RGB = (150, 92, 50)
GALVANISED: RGB = (168, 172, 176)
STOCK_WATER: RGB = (92, 124, 140)
WAGON_RED: RGB = (156, 60, 44)
WHEEL_OCHRE: RGB = (204, 152, 64)
FURROW: RGB = (128, 104, 70)
RUT: RGB = (104, 86, 60)
BURLAP: RGB = (196, 170, 120)
CAST_SHADE: RGB = (24, 22, 30)
BLACK: RGB = (0, 0, 0)


def _cast_shadow(
    p: Painter, ground: tuple[float, float, float, float], high: float, k: float = 0.22
) -> None:
    """The shadow a block `high` metres tall on `ground` (u0, u1, v0, v1) casts over the ground
    away from the light, to the right."""
    u0, u1, v0, v1 = ground
    d = high * k
    a = MAIZE_SITE.at
    p.glaze(
        [a(u0, v0), a(u1, v0), a(u1 + d, v0 + d), a(u1 + d, v1 + d), a(u0 + d, v1 + d), a(u0, v1)],
        CAST_SHADE,
        0.28,
    )


def _worn_ground(p: Painter, spots: list[tuple[float, float, float, float]]) -> None:
    """Patches of ground worn bare round (u, v), `wide` across and `deep` back (u, v, wide,
    deep), melting into the land round them."""
    blobs = []
    for u, v, wide, deep in spots:
        x, y = MAIZE_SITE.at(u, v)
        blobs.append((x - wide * M, y - deep * M / 2, x + wide * M, y + deep * M / 2))
    p.soft(blobs, (132, 112, 78), 0.55, 1.0)


def _gothic_window(p: Painter, face: Face, s: float, z0: float, z1: float, wide: float) -> None:
    """A pointed Gothic window `wide` across at `s` along a wall, from `z0` up to its point at
    `z1`: a white frame, dark glass with the sky in its top, a mullion and a transom."""
    a = face.at
    h = wide / 2
    spring = z1 - wide * 0.75

    def outline(grow: float) -> list[Point]:
        return [
            a(s - h - grow, z0 - grow),
            a(s + h + grow, z0 - grow),
            a(s + h + grow, spring),
            a(s, z1 + grow),
            a(s - h - grow, spring),
        ]

    p.polygon(outline(0.12), face.tone(WHITE_TRIM))
    p.polygon(outline(-0.06), face.tone(WINDOW))
    p.polygon(
        [a(s - h + 0.06, spring), a(s, z1 - 0.06), a(s, spring - 0.3)],
        face.tone(shade(WINDOW, 1.55)),
    )
    _rod(p, face, (s, z0), (s, z1 - 0.1), 0.06, WHITE_TRIM)
    _rod(p, face, (s - h, spring - 0.25), (s + h, spring - 0.25), 0.05, WHITE_TRIM)
    _ledge(p, face, s - h - 0.1, s + h + 0.1, z0, 0.12, 0.07, WHITE_TRIM)


def _corn_belt_house(p: Painter, u: float, v: float, rng: random.Random) -> None:
    """A Corn Belt farmhouse 9.5 by 6 m with its left corner at (u, v): two storeys of straw
    clapboard on a brick foundation, white corner boards, sash windows with green shutters, a
    gable roof of grey shingles with a steep cross gable over the door holding a pointed Gothic
    window, a brick stack inside each gable and a porch along its front on white posts, under a
    green tin roof."""
    f = Frame(*MAIZE_SITE.at(u, v))
    long, deep, high, rise = 9.5, 6.0, 5.6, 3.0
    floor = 0.75
    door = long / 2
    _cast_shadow(p, (u, u + long, v, v + deep), high + rise * 0.6)
    lit, side = _hall(p, f, (0, long, 0, deep), 0, high, CLAPBOARD)
    for face, width in ((lit, long), (side, deep)):
        _boarding(p, Wall(face, width, high), floor, high, CLAPBOARD, rng)
        _pane(p, face, 0, width, 0, floor, FOUNDATION)
        for course in (0.25, 0.5):
            _rod(p, face, (0, course), (width, course), 0.03, shade(FOUNDATION, 0.8))
        _ledge(p, face, 0, width, floor, 0.06, 0.08, WHITE_TRIM)
        for s0, s1 in ((0, 0.2), (width - 0.2, width)):
            _pane(p, face, s0, s1, floor, high, WHITE_TRIM)
        _pane(p, face, 0, width, high - 0.3, high, WHITE_TRIM)
    sash = {"bars": "sash", "shutters": SHUTTER}
    for s in (1.2, 3.0, door, long - 3.0, long - 1.2):
        if s != door:
            _casement(p, lit, s, 1.35, 2.95, 0.8, CLAPBOARD, WHITE_TRIM, **sash)
        _casement(p, lit, s, 3.65, 5.0, 0.8, CLAPBOARD, WHITE_TRIM, **sash)
    _front_door(p, lit, door, 1.0, floor, 2.25, CLAPBOARD, (96, 62, 44), WHITE_TRIM, glazed=True)
    for s in (1.6, deep - 1.6):
        _casement(p, side, s, 1.35, 2.95, 0.8, CLAPBOARD, WHITE_TRIM, **sash)
        _casement(p, side, s, 3.65, 5.0, 0.8, CLAPBOARD, WHITE_TRIM, **sash)
    eave, verge, lift = 0.4, 0.3, 0.2
    k = (rise - lift) / (deep / 2)
    ze, zt = high + lift - eave * k, high + rise
    _shadow(p, lit, 0, long, ze - 0.35, high, 0.26)
    run, reach = long + 2 * verge, deep / 2 + eave
    ridge = ((0, reach), (run, reach))
    front = Slope((-verge, -eave, ze), (1, 0), (0, 1), k, run, ridge)
    back = Slope((long + verge, deep + eave, ze), (-1, 0), (0, -1), k, run, ridge)
    end = Face(f, long, 0, False)
    _roof_plane(p, f, back, shade(SHINGLE, 0.62), "slate", rng)
    p.polygon(
        [end.at(0, high - 0.1), end.at(deep, high - 0.1), end.at(deep / 2, zt)],
        end.tone(CLAPBOARD),
    )
    gable = Wall(end, deep, high, zt)
    _boarding(p, gable, high, zt, CLAPBOARD, rng)
    _casement(p, end, deep / 2, 6.15, 7.1, 0.7, CLAPBOARD, WHITE_TRIM, bars="sash")
    _verge_shadow(p, gable)
    _strip(p, f, back, 0, verge, shade(SHINGLE, 0.62))
    _roof_plane(p, f, front, SHINGLE, "slate", rng)
    _caps(p, f, front, SHINGLE)
    roof = Roof((front, back))
    for u0 in (0.6, long - 1.3):
        _chimney_stack(p, f, roof, (u0, u0 + 0.7, deep / 2 - 0.3, deep / 2 + 0.4), zt + 0.9, BRICK)
    _cross_gable(p, f, door, 1.45, high, 2.9, (k, ze, eave), rng)
    verge_line = [
        (long + verge, -eave, ze),
        (long + verge, deep / 2, zt),
        (long + verge, deep + eave, ze),
    ]
    _fascia(p, f, verge_line, 0.22, shade(WHITE_TRIM, SHADED))
    _gutter(p, f, front, WHITE_TRIM, 1)
    _house_porch(p, f, lit, long, door, floor, rng)


def _cross_gable(
    p: Painter,
    f: Frame,
    s: float,
    half: float,
    high: float,
    rise: float,
    roof: tuple[float, float, float],
    rng: random.Random,
) -> None:
    """A steep gable `half` wide either side of `s` rising `rise` over the eaves out of the
    front of a roof of pitch, eave height and overhang `roof`, its face flush with the lit wall
    under it, clapboarded, with a pointed window, white bargeboards and a finial; its far plane
    faces away and does not show."""
    k, ze, eave = roof
    top = high + rise
    meet = (top - ze) / k - eave
    a = f.at
    over, out = 0.3, 0.25
    face = Face(f, s - half, 0, True)
    p.polygon(
        [face.at(0, high - 0.3), face.at(2 * half, high - 0.3), face.at(half, top)], CLAPBOARD
    )
    gable = Wall(face, 2 * half, high - 0.3, top)
    _boarding(p, gable, high - 0.3, top, CLAPBOARD, rng)
    _gothic_window(p, face, half, high + 0.2, top - 0.5, 0.62)
    _verge_shadow(p, gable)
    apex, back = a(s, -eave - out, top + 0.15), a(s, meet, top + 0.15)
    p.polygon(
        [a(s + half + over, -eave, ze), apex, back], shade(SHINGLE, 0.86), shade(SHINGLE, 0.6)
    )
    _bar(p, apex, back, 0.18 * M, shade(SHINGLE, 1.2))
    for end in (s - half - over, s + half + over):
        _bar(p, a(end, -eave - 0.05, ze), apex, 0.2 * M, WHITE_TRIM)
    _bar(p, apex, (apex[0], apex[1] - 0.8 * M), 0.1 * M, WHITE_TRIM)


def _house_porch(
    p: Painter, f: Frame, face: Face, long: float, door: float, floor: float, rng: random.Random
) -> None:
    """A porch along a farmhouse's lit wall `long` metres: a deck of grey boards over white
    lattice in the shade of its roof, steps up to the door at `door`, turned white posts with a
    railing of balusters between them and a lean-to roof of green tin with a white frieze."""
    s0, s1, out, eave = 0.3, long - 0.3, 2.2, 2.95
    lattice = shade(WHITE_TRIM, 0.9)
    lit, side = _hall(p, f, face.jut(s0, s1, out), 0, floor, lattice, PORCH_DECK)
    at = face.at
    for board in range(1, 8):
        o = out * board / 8
        _bar(p, at(s0, floor, o), at(s1, floor, o), 0.03 * M, shade(PORCH_DECK, 0.85))
    p.glaze(
        [at(s0, floor), at(s1, floor), at(s1, eave + 0.45), at(s0, eave + 0.45)], CAST_SHADE, 0.3
    )
    p.glaze(
        [at(s0, floor), at(s1, floor), at(s1, floor, out * 0.7), at(s0, floor, out * 0.7)],
        CAST_SHADE,
        0.2,
    )
    for skirt, length in ((lit, s1 - s0), (side, out)):
        x = 0.15
        while x < length - 0.1:
            _rod(p, skirt, (x, 0.05), (x + 0.5, floor - 0.08), 0.04, shade(lattice, 0.7))
            _rod(p, skirt, (x + 0.5, 0.05), (x, floor - 0.08), 0.04, shade(lattice, 0.7))
            x += 0.5
    u0, u1, _, _ = face.jut(door - 0.75, door + 0.75, 0)
    for step in range(3):
        reach = out + 0.3 * (3 - step)
        ground = (u0, u1, -reach, -out + 0.02)
        _hall(p, f, ground, 0, floor * (step + 1) / 3, shade(PORCH_DECK, 0.85), PORCH_DECK)
    posts = [s0 + 0.12, door - 2.3, door - 0.85, door + 0.85, door + 2.3, s1 - 0.12]
    rail, o = floor + 0.85, out - 0.12
    for left, right in itertools.pairwise(posts):
        if left < door < right:
            continue
        x = left + 0.17
        while x < right - 0.1:
            _rod(p, face, (x, floor), (x, rail), 0.05, WHITE_TRIM, o)
            x += 0.17
        _rod(p, face, (left, rail), (right, rail), 0.09, WHITE_TRIM, o)
        _rod(p, face, (left, floor + 0.1), (right, floor + 0.1), 0.06, WHITE_TRIM, o)
    for x in posts:
        _rod(p, face, (x, floor), (x, eave), 0.15, WHITE_TRIM, o)
        _rod(p, face, (x, floor), (x, floor + 0.25), 0.22, WHITE_TRIM, o)
        _rod(p, face, (x, eave - 0.35), (x, eave - 0.2), 0.22, WHITE_TRIM, o)
    run, reach = s1 - s0 + 0.3, out + 0.25
    lean = Slope(
        (s0 - 0.15, -reach, eave), (1, 0), (0, 1), 0.45 / reach, run, ((0, reach), (run, reach))
    )
    _roof_plane(p, f, lean, shade(PORCH_ROOF, 1.08), "seam", rng)
    _fascia(p, f, [lean.spot(0, 0), lean.spot(lean.length, 0)], 0.22, WHITE_TRIM)
    end = s1 + 0.15
    p.polygon(
        [
            at(end, eave + 0.45),
            at(end, eave, reach),
            at(end, eave - 0.22, reach),
            at(end, eave + 0.25),
        ],
        shade(WHITE_TRIM, SHADED),
    )


def _crib_wall(
    p: Painter,
    face: Face,
    width: float,
    low: float,
    high: float,
    flare: float,
    rng: random.Random,
) -> None:
    """A wall of a corn crib `width` metres long from its floor `low` up to its eaves `high`,
    leaning out `flare` at the top: golden cobs packed behind horizontal slats with gaps between
    them, nailed to studs, with a sill and a plate."""
    deep = width

    def at(s: float, z: float) -> Point:
        o = flare * (z - low) / (high - low)
        if face.lit:
            return face.at(s, z, o)
        return face.at(s * (deep + 2 * o) / deep - o, z, o)

    p.polygon([at(0, low), at(width, low), at(width, high), at(0, high)], face.tone(COB, 0.9))
    for _ in range(int(width * (high - low) * 16)):
        x, y = at(rng.uniform(0.05, width - 0.05), rng.uniform(low + 0.05, high - 0.05))
        r = rng.uniform(0.06, 0.11) * M
        tone = rng.choice((0.84, 0.94, 1.0, 1.08, 1.16))
        p.blob(x - r, y - r * 0.7, x + r, y + r * 0.7, face.tone(COB, tone))
    z = low + 0.1
    while z < high - 0.05:
        _bar(p, at(0, z), at(width, z), 0.07 * M, face.tone(CRIB_SLAT))
        z += 0.28
    studs = [0.08, width - 0.08] + ([width / 4, width / 2, 3 * width / 4] if face.lit else [])
    for s in studs:
        _bar(p, at(s, low), at(s, high), 0.14 * M, face.tone(CRIB_SLAT, 0.94))
    _bar(p, at(0, high - 0.08), at(width, high - 0.08), 0.18 * M, face.tone(CRIB_SLAT, 0.9))
    _bar(p, at(0, low + 0.06), at(width, low + 0.06), 0.14 * M, face.tone(CRIB_SLAT, 0.8))


def _corn_crib(p: Painter, u: float, v: float, rng: random.Random) -> None:
    """A Corn Belt corn crib 10 by 2.6 m with its left corner at (u, v): a slatted timber bin on
    concrete piers, its walls flaring out as they rise so the rain runs off, golden cobs packed
    behind the slats up to the eaves, a plank door and a hatch in its end, and a low gable roof
    of galvanised corrugated iron streaked with rust."""
    f = Frame(*MAIZE_SITE.at(u, v))
    long, deep, low, high, flare, rise = 10.0, 2.6, 0.6, 5.0, 0.5, 1.2
    _cast_shadow(p, (u, u + long, v, v + deep), high + rise * 0.5)
    a = f.at
    piers = [0.2 + (long - 0.4) * k / 5 for k in range(6)]
    for s in piers:
        _hall(p, f, (s - 0.18, s + 0.18, deep - 0.4, deep - 0.05), 0, low, PIER, shade(PIER, 1.1))
    p.polygon(
        [a(0, 0.2, low), a(long, 0.2, low), a(long, deep - 0.2, low), a(0, deep - 0.2, low)],
        (60, 52, 44),
    )
    for s in piers:
        _hall(p, f, (s - 0.18, s + 0.18, 0.05, 0.4), 0, low, PIER, shade(PIER, 1.1))
    side = Face(f, long, 0, False)
    _crib_wall(p, Face(f, 0, 0, True), long, low, high, flare, rng)
    _crib_wall(p, side, deep, low, high, flare, rng)

    def end(s: float, z: float) -> Point:
        o = flare * (z - low) / (high - low)
        return side.at(s * (deep + 2 * o) / deep - o, z, o)

    door = [end(0.5, low + 0.05), end(1.7, low + 0.05), end(1.7, low + 2.2), end(0.5, low + 2.2)]
    p.polygon(door, side.tone(CRIB_SLAT, 1.02), side.tone(CRIB_SLAT, 0.7))
    for s in (0.8, 1.1, 1.4):
        _bar(p, end(s, low + 0.1), end(s, low + 2.15), 0.03 * M, side.tone(CRIB_SLAT, 0.75))
    _bar(p, end(0.55, low + 0.3), end(1.65, low + 1.95), 0.08 * M, side.tone(CRIB_SLAT, 0.85))
    eave = 0.35
    half = deep / 2 + flare + eave
    ze = high - 0.05
    zt = ze + rise
    run = long + 0.6
    ridge = ((0, half), (run, half))
    front = Slope((-0.3, -flare - eave, ze), (1, 0), (0, 1), rise / half, run, ridge)
    back = Slope((long + 0.3, deep + flare + eave, ze), (-1, 0), (0, -1), rise / half, run, ridge)
    _roof_plane(p, f, back, shade(CRIB_TIN, 0.6), "seam", rng)
    gable = [
        side.at(-flare, high, flare),
        side.at(deep + flare, high, flare),
        side.at(deep / 2, zt - 0.1, flare),
    ]
    p.polygon(gable, side.tone(CRIB_SLAT))
    hatch = [
        side.at(deep / 2 - 0.4, high + 0.1, flare),
        side.at(deep / 2 + 0.4, high + 0.1, flare),
        side.at(deep / 2 + 0.4, high + 0.7, flare),
        side.at(deep / 2 - 0.4, high + 0.7, flare),
    ]
    p.polygon(hatch, (52, 44, 36))
    _roof_plane(p, f, front, CRIB_TIN, "seam", rng)
    for _ in range(6):
        along = rng.uniform(0.5, run - 0.5)
        streak = [
            f.spot(front.spot(along - 0.12, 0.05)),
            f.spot(front.spot(along + 0.12, 0.05)),
            f.spot(front.spot(along + 0.05, rng.uniform(0.6, 1.5))),
        ]
        p.glaze(streak, (160, 92, 52), 0.45)
    _bar(
        p,
        f.spot(front.spot(0, half)),
        f.spot(front.spot(run, half)),
        0.14 * M,
        shade(CRIB_TIN, 1.2),
    )
    verge = [
        (long + 0.3, -flare - eave, ze),
        (long + 0.3, deep / 2, zt),
        (long + 0.3, deep + flare + eave, ze),
    ]
    _fascia(p, f, verge, 0.12, shade(CRIB_TIN, 0.7))


def _cob_heap(
    p: Painter, x: float, y: float, wide: float, tall: float, rng: random.Random, deep: float = 0.5
) -> None:
    """A heap of golden cobs on (x, y) on the screen, `wide` metres across, `deep` times as deep
    back and `tall` high: a mound lit on the left, every cob a short gold stroke laid on it from
    the back of the heap to its front, a pale stalk end showing here and there."""
    rx, ry = wide / 2 * M, wide / 2 * deep * M

    def lift(r: float) -> float:
        return tall * M * (1 - r**1.6) ** 0.8

    rim = [
        (x + rx * math.cos(t), y + ry * math.sin(t)) for t in (math.pi * k / 12 for k in range(13))
    ]
    crown = [
        (x + rx * 0.75 * math.cos(t), y + ry * 0.75 * math.sin(t) - lift(0.75))
        for t in (math.pi + math.pi * k / 8 for k in range(9))
    ]
    p.polygon([*rim, (x - rx, y), *crown[::-1], (x + rx, y)], shade(COB, 0.86))
    cobs = []
    for _ in range(int(wide * wide * deep * (1 + tall) * 42)):
        r, t = rng.uniform(0, 1) ** 0.55, rng.uniform(0, 2 * math.pi)
        cobs.append((math.sin(t) * r, r, t))
    for _, r, t in sorted(cobs):
        cx, cy = x + rx * r * math.cos(t), y + ry * r * math.sin(t) - lift(r)
        light = 1 - 0.22 * r**0.6 * math.cos(t) + 0.1 * (1 - r)
        turn = rng.uniform(0, math.pi)
        dx, dy = math.cos(turn) * 0.11 * M, math.sin(turn) * 0.055 * M
        tone = light * rng.choice((0.8, 0.92, 1.0, 1.06, 1.12))
        _bar(p, (cx - dx, cy - dy), (cx + dx, cy + dy), 0.075 * M, shade(COB, tone))
        if rng.random() < 0.12:
            r0 = 0.03 * M
            p.blob(cx + dx - r0, cy + dy - r0, cx + dx + r0, cy + dy + r0, (214, 196, 150))


def _round_crib(p: Painter, u: float, v: float, rng: random.Random) -> None:
    """A round crib 4 m across standing at (u, v): a ring of weathered snow fence 2.4 m high
    wired round three posts, golden cobs showing between its laths, heaped up over its top in a
    mound of cobs."""
    radius, high = 2.0, 2.4
    x, y = MAIZE_SITE.at(u, v)
    rx, ry = radius * M, radius * M / 2

    def ring(z: float, t0: float = 0, turns: float = 1, steps: int = 16) -> list[Point]:
        return [
            (x + rx * math.cos(t), y + ry * math.sin(t) - z * M)
            for t in (t0 + math.pi * turns * k / steps for k in range(steps + 1))
        ]

    shadow = [(px + 1.0 * M, py + 0.15 * M) for px, py in ring(0, 0, 2, 24)]
    p.glaze(shadow, CAST_SHADE, 0.3)
    p.polygon(ring(high, math.pi) + ring(0), shade(COB, 0.82))
    for _ in range(320):
        t, z = rng.uniform(0, math.pi), rng.uniform(0.05, high - 0.05)
        cx, cy = x + rx * math.cos(t), y + ry * math.sin(t) - z * M
        r = rng.uniform(0.06, 0.1) * M
        light = (1.14 - 0.18 * (1 + math.cos(t))) * rng.choice((0.84, 0.94, 1.0, 1.1))
        p.blob(cx - r, cy - r * 0.7, cx + r, cy + r * 0.7, shade(COB, light))
    for k in range(20):
        t = math.pi * (k + 0.5) / 20
        cx, cy = x + rx * math.cos(t), y + ry * math.sin(t)
        light = 1.05 - 0.175 * (1 + math.cos(t))
        _bar(p, (cx, cy + 0.04 * M), (cx, cy - (high + 0.12) * M), 0.045 * M, shade(LATH, light))
    for z in (0.3, high - 0.3):
        hoop = ring(z)
        for p0, p1 in itertools.pairwise(hoop):
            _bar(p, p0, p1, 0.035 * M, (84, 82, 80))
    for t in (0.15 * math.pi, 0.5 * math.pi, 0.85 * math.pi):
        cx, cy = x + rx * math.cos(t), y + ry * math.sin(t)
        post = shade((112, 92, 70), 1.05 - 0.15 * (1 + math.cos(t)))
        _bar(p, (cx, cy + 0.05 * M), (cx, cy - (high + 0.2) * M), 0.1 * M, post)
    _cob_heap(p, x, y - high * M, 2 * radius + 0.1, 1.4, rng)


def _dropped_cobs(p: Painter, spots: list[tuple[float, float]], rng: random.Random) -> None:
    """A few cobs dropped on the ground round each of `spots` (u, v)."""
    for u, v in spots:
        for _ in range(5):
            x, y = MAIZE_SITE.at(u + rng.uniform(-0.9, 0.9), v + rng.uniform(-0.6, 0.6))
            turn = rng.uniform(0, math.pi)
            dx, dy = math.cos(turn) * 0.1 * M, math.sin(turn) * 0.05 * M
            tone = rng.choice((0.9, 1.05))
            _bar(p, (x - dx, y - dy), (x + dx, y + dy), 0.07 * M, shade(COB, tone))


def _wagon_wheel(p: Painter, u: float, v: float, radius: float, paint: RGB) -> None:
    """A spoked wagon wheel `radius` metres standing along the lit walls at (u, v): a painted
    felloe and twelve spokes in an iron tyre round a dark hub."""
    a = MAIZE_SITE.at

    def rim(r: float, t: float) -> Point:
        return a(u + r * math.cos(t), v, radius + r * math.sin(t))

    hub = a(u, v, radius)
    for k in range(12):
        _bar(p, hub, rim(radius * 0.9, 2 * math.pi * k / 12), 0.045 * M, shade(paint, 1.1))
    for r, wide, colour in ((radius * 0.92, 0.09, paint), (radius, 0.06, (54, 52, 52))):
        tyre = [rim(r, 2 * math.pi * k / 24) for k in range(25)]
        for p0, p1 in itertools.pairwise(tyre):
            _bar(p, p0, p1, wide * M, colour)
    r0 = 0.11 * M
    p.blob(hub[0] - r0, hub[1] - r0, hub[0] + r0, hub[1] + r0, (60, 58, 56))


def _cob_wagon(p: Painter, u: float, v: float, rng: random.Random) -> None:
    """A farm wagon 3.6 m long with its back left corner at (u, v): a red box of boards on four
    spoked wheels painted ochre with iron tyres, heaped over its sides with golden cobs, its
    tongue down on the ground."""
    a = MAIZE_SITE.at
    long, wide, floor, sides = 3.6, 1.5, 0.95, 0.6
    _cast_shadow(p, (u, u + long, v, v + wide), 1.6)
    wheels = ((u + 0.7, 0.55), (u + long - 0.6, 0.45))
    for uu, r in wheels:
        _wagon_wheel(p, uu, v + wide + 0.1, r, shade(WHEEL_OCHRE, 0.7))
    _bar(p, a(u + 0.7, v + 0.2, 0.55), a(u + long - 0.6, v + 0.2, 0.45), 0.12 * M, (60, 50, 44))
    f = Frame(*a(u, v))
    lit, side = _hall(p, f, (0, long, 0, wide), floor, floor + sides, WAGON_RED, None)
    for face, width in ((lit, long), (side, wide)):
        for z in (floor + 0.2, floor + 0.4):
            _rod(p, face, (0, z), (width, z), 0.03, shade(WAGON_RED, 0.72))
        for s in (0.05, width - 0.05):
            _rod(p, face, (s, floor), (s, floor + sides), 0.08, shade(WAGON_RED, 0.8))
    top = floor + sides
    load = [f.at(0, 0, top), f.at(long, 0, top), f.at(long, wide, top), f.at(0, wide, top)]
    p.polygon(load, shade(COB, 0.8))
    _cob_heap(p, *f.at(long / 2, wide / 2, top), 3.2, 0.7, rng, 0.38)
    _bar(p, lit.at(0, top), lit.at(long, top), 0.07 * M, shade(WAGON_RED, 1.15))
    _bar(p, side.at(0, top), side.at(wide, top), 0.07 * M, shade(WAGON_RED, 0.95))
    for uu, r in wheels:
        _wagon_wheel(p, uu, v - 0.1, r, WHEEL_OCHRE)
    tongue = a(u + long, v + wide / 2, 0.55), a(u + long + 2.0, v + wide / 2 - 0.2, 0.05)
    _bar(p, *tongue, 0.1 * M, (120, 92, 64))


def _maize_plant(p: Painter, x: float, y: float, tall: float, rng: random.Random) -> None:
    """A maize plant `tall` metres high standing at (x, y) on the screen: a stalk with long
    leaves arching up and out either side of it and drooping at their tips, lit on the left and
    above, a cob in its pale husk with a tuft of silk, and a pale golden tassel at its top."""
    top = y - tall * M
    _bar(p, (x, y), (x, top + 0.25 * M), 0.08 * M, shade(MAIZE_STALK, 0.95))
    _bar(p, (x - 0.02 * M, y), (x - 0.02 * M, top + 0.3 * M), 0.025 * M, shade(MAIZE_STALK, 1.25))
    leaves = 9
    for k in range(leaves):
        t = 0.14 + 0.72 * k / leaves + rng.uniform(-0.03, 0.03)
        side = (1 if k % 2 else -1) * rng.choice((1, 1, 1, -1))
        out = side * rng.uniform(0.6, 1.0)
        depth = rng.uniform(-0.25, 0.25)
        length = (0.85 - 0.35 * t) * rng.uniform(0.85, 1.1)
        lift = rng.uniform(0.45, 0.7)
        tone = (1.0 - 0.18 * out + 0.22 * (t - 0.5)) * rng.uniform(0.93, 1.07)
        bx, by = x, y - tall * t * M
        blade = []
        for i in range(6):
            w = i / 5
            rise = lift * math.sin(w * math.pi * 0.7) - 0.45 * w**2.5
            blade.append((bx + out * 0.62 * length * w * M, by + (depth * w - rise) * length * M))
        for i, (p0, p1) in enumerate(itertools.pairwise(blade)):
            _bar(p, p0, p1, (0.12 - 0.018 * i) * M, shade(MAIZE_LEAF, tone))
        _bar(p, blade[1], blade[3], 0.025 * M, shade(MAIZE_LEAF, tone * 1.22))
    ear = y - tall * 0.44 * M
    tip = (x + rng.choice((-1, 1)) * 0.13 * M, ear - 0.24 * M)
    _bar(p, (x, ear), tip, 0.11 * M, HUSK)
    _bar(p, (x, ear), tip, 0.035 * M, shade(HUSK, 1.15))
    p.blob(tip[0] - 0.045 * M, tip[1] - 0.06 * M, tip[0] + 0.045 * M, tip[1] + 0.02 * M, SILK)
    head = top + 0.3 * M
    _bar(p, (x, head), (x, top - 0.05 * M), 0.045 * M, TASSEL)
    for k in range(4):
        turn = math.pi / 2 + (k - 1.5) * 0.55
        start = (x, head - (0.06 + 0.05 * k) * M)
        end = (x + math.cos(turn) * 0.26 * M, start[1] - math.sin(turn) * 0.16 * M + 0.1 * M)
        _bar(p, start, end, 0.03 * M, shade(TASSEL, 1.04 - 0.07 * k))


def _maize_rows(p: Painter, rows: list[tuple[float, float, float]], rng: random.Random) -> None:
    """Rows of maize on a strip of ridged soil, each running along the lit walls at `v` from
    `u0` to `u1` (v, u0, u1), a plant every half metre, the shade deep among the stalks and each
    row casting its shadow to the right."""
    a = MAIZE_SITE.at
    blobs = []
    for v, u0, u1 in rows:
        for k in range(6):
            x, y = a(u0 + (u1 - u0) * k / 5, v)
            blobs.append((x - 1.4 * M, y - 0.9 * M, x + 1.4 * M, y + 0.9 * M))
    p.soft(blobs, FURROW, 0.9, 0.6)
    for v, u0, u1 in rows:
        _bar(p, a(u0 - 0.5, v - 0.45), a(u1 + 0.5, v - 0.45), 0.22 * M, shade(FURROW, 0.8))
        _bar(p, a(u0 - 0.5, v + 0.02), a(u1 + 0.5, v + 0.02), 0.2 * M, shade(FURROW, 1.12))
    for v, u0, u1 in rows:
        shadow = [a(u0, v + 0.2), a(u1, v + 0.2), a(u1 + 1.1, v + 1.3), a(u0 + 1.1, v + 1.3)]
        p.glaze(shadow, CAST_SHADE, 0.22)
    for v, u0, u1 in sorted(rows, reverse=True):
        core = [
            a(u0 + 0.1, v, 0.25),
            a(u1 - 0.1, v, 0.25),
            a(u1 - 0.1, v, 1.6),
            a(u0 + 0.1, v, 1.6),
        ]
        p.polygon(core, shade(MAIZE_LEAF, 0.4))
        plants = []
        u = u0 + rng.uniform(0, 0.15)
        while u < u1:
            plants.append((u, v + rng.uniform(-0.06, 0.06)))
            u += 0.48 + rng.uniform(-0.06, 0.06)
        for u, vv in sorted(plants, key=lambda spot: spot[0] - spot[1]):
            _maize_plant(p, *a(u, vv), rng.uniform(2.15, 2.55), rng)


def _scarecrow(p: Painter, u: float, v: float) -> None:
    """A scarecrow 1.9 m tall standing at (u, v) on a post: arms out on a crossbar in a faded
    red shirt, blue overalls, straw sticking out at its cuffs and a battered straw hat."""
    a = MAIZE_SITE.at
    post, shirt, overalls, straw = (112, 86, 60), (178, 60, 48), (64, 86, 130), (222, 196, 112)
    x, y = a(u, v)
    p.blob(x - 0.2 * M, y - 0.06 * M, x + 0.5 * M, y + 0.1 * M, CAST_SHADE, 80)
    _bar(p, (x, y), (x, y - 1.9 * M), 0.07 * M, post)
    hands = a(u - 0.55, v + 0.15, 1.45), a(u + 0.55, v - 0.15, 1.45)
    _bar(p, *hands, 0.06 * M, post)
    _bar(p, a(u - 0.5, v + 0.14, 1.45), a(u + 0.5, v - 0.14, 1.45), 0.16 * M, shirt)
    _bar(p, a(u - 0.45, v + 0.13, 1.47), a(u, v, 1.47), 0.05 * M, shade(shirt, 1.2))
    for hand in hands:
        for dx in (-0.06, 0.0, 0.06):
            _bar(p, hand, (hand[0] + dx * M, hand[1] + 0.14 * M), 0.025 * M, straw)
    bib = [(-0.16, 1.55), (0.16, 1.55), (0.14, 0.95), (-0.14, 0.95)]
    p.polygon([(x + dx * M, y - dz * M) for dx, dz in bib], overalls)
    _bar(p, (x - 0.08 * M, y - 0.95 * M), (x - 0.1 * M, y - 0.5 * M), 0.1 * M, shade(overalls, 0.9))
    _bar(
        p, (x + 0.08 * M, y - 0.95 * M), (x + 0.1 * M, y - 0.5 * M), 0.1 * M, shade(overalls, 0.75)
    )
    p.blob(x - 0.13 * M, y - 1.8 * M, x + 0.13 * M, y - 1.55 * M, (226, 210, 170))
    p.blob(x - 0.27 * M, y - 1.86 * M, x + 0.27 * M, y - 1.74 * M, straw)
    p.blob(x - 0.13 * M, y - 2.0 * M, x + 0.13 * M, y - 1.8 * M, shade(straw, 0.9))


def _cart_ruts(p: Painter, points: list[tuple[float, float]]) -> None:
    """A cart track over the ground through `points` (u, v): two dark ruts worn into it,
    softened at their edges."""
    a = MAIZE_SITE.at
    for side in (-0.55, 0.55):
        blobs = []
        for (u0, v0), (u1, v1) in itertools.pairwise(points):
            steps = max(1, round(math.hypot(u1 - u0, v1 - v0) / 0.3))
            for i in range(steps + 1):
                x, y = a(u0 + (u1 - u0) * i / steps, v0 + (v1 - v0) * i / steps + side)
                blobs.append((x - 0.25 * M, y - 0.12 * M, x + 0.25 * M, y + 0.12 * M))
        p.soft(blobs, RUT, 0.55, 0.3)


def _windpump(p: Painter, u: float, v: float) -> None:
    """A windmill water pump on a lattice steel tower 9 m tall standing at (u, v): four legs
    tapering up to its head, braced crosswise, a wheel of eighteen sheet-steel sails turned to
    the wind with its tail vane behind, and the pump rod down its middle."""
    a = MAIZE_SITE.at
    base, head, tall = 1.2, 0.3, 9.0
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]

    def leg(i: int, z: float) -> Point:
        su, sv = corners[i]
        h = base + (head - base) * z / tall
        return a(u + su * h, v + sv * h, z)

    for i in (3, 2, 0, 1):
        _bar(p, leg(i, 0), leg(i, tall), 0.12 * M, shade(GALVANISED, 0.9 if i in (0, 3) else 0.75))
    for z0, z1 in ((0.3, 2.6), (2.6, 4.8), (4.8, 6.9), (6.9, 8.8)):
        for i, j in ((0, 1), (1, 2)):
            tone = shade(GALVANISED, 0.85 if i == 0 else 0.68)
            _bar(p, leg(i, z0), leg(j, z1), 0.05 * M, tone)
            _bar(p, leg(j, z0), leg(i, z1), 0.05 * M, tone)
            _bar(p, leg(i, z1), leg(j, z1), 0.06 * M, tone)
    _bar(p, a(u, v, 0.3), a(u, v, tall), 0.05 * M, (90, 88, 86))
    hub = a(u + 0.3, v - 0.3, tall + 0.7)
    _bar(p, a(u - 0.4, v + 0.4, tall + 0.7), a(u - 2.2, v + 2.0, tall + 0.75), 0.08 * M, GALVANISED)
    vane = [
        a(u - 1.5, v + 1.4, tall + 0.55),
        a(u - 2.4, v + 2.2, tall + 0.4),
        a(u - 2.4, v + 2.2, tall + 1.25),
        a(u - 1.5, v + 1.4, tall + 0.95),
    ]
    p.polygon(vane, shade(GALVANISED, 1.05), shade(GALVANISED, 0.6))
    _bar(p, a(u, v, tall), hub, 0.18 * M, (80, 80, 82))

    def rim(r: float, t: float) -> Point:
        return hub[0] + r * math.cos(t) * M * 0.7, hub[1] - r * (
            math.sin(t) - 0.12 * math.cos(t)
        ) * M

    for k in range(18):
        t = 2 * math.pi * (k + 0.5) / 18
        sail = [rim(0.35, t - 0.12), rim(1.25, t - 0.15), rim(1.25, t + 0.1), rim(0.35, t + 0.08)]
        p.polygon(sail, shade(GALVANISED, 1.15 if math.cos(t) < 0 else 0.92))
    r0 = 0.15 * M
    p.blob(hub[0] - r0, hub[1] - r0, hub[0] + r0, hub[1] + r0, (70, 70, 72))


def _stock_tank(p: Painter, u: float, v: float, pump: tuple[float, float]) -> None:
    """A round galvanised stock tank 2.2 m across standing at (u, v), full to its rim with
    water, which a pipe brings from the pump at `pump` (u, v)."""
    a = MAIZE_SITE.at
    x, y = a(u, v)
    radius, high = 1.1 * M, 0.7 * M
    p.blob(x - radius, y - radius * 0.3, x + radius * 1.6, y + radius * 0.6, CAST_SHADE, 70)
    _turned(p, x, y, [(0, radius), (high, radius)], GALVANISED, STOCK_WATER)
    for z in (0.2 * M, 0.45 * M):
        hoop = [
            (x + radius * math.cos(t), y - z + radius / 2 * math.sin(t))
            for t in (math.pi * k / 10 for k in range(11))
        ]
        for p0, p1 in itertools.pairwise(hoop):
            _bar(p, p0, p1, 0.04 * M, shade(GALVANISED, 0.8))
    p.blob(
        x - radius * 0.6,
        y - high - radius * 0.2,
        x - radius * 0.1,
        y - high,
        shade(STOCK_WATER, 1.35),
    )
    _bar(p, a(*pump, 0.9), a(u + 0.4, v + 0.6, 0.85), 0.07 * M, (80, 80, 82))
    _bar(p, a(*pump, 0.3), a(*pump, 1.0), 0.16 * M, (96, 96, 98))


def _grain_sacks(p: Painter, spots: list[tuple[float, float]]) -> None:
    """Burlap sacks of shelled maize standing at each of `spots` (u, v), tied off at their
    necks."""
    w, h = 0.36 * M, 0.95 * M
    for u, v in sorted(spots, key=lambda spot: spot[0] - spot[1]):
        x, y = MAIZE_SITE.at(u, v)
        p.blob(x - w * 1.3, y - 0.12 * M, x + w * 1.6, y + 0.18 * M, CAST_SHADE, 70)
        p.ellipse(x - w, y - h, x + w, y + 0.05 * M, BURLAP)
        p.blob(x - w * 0.7, y - h * 0.9, x - w * 0.05, y - h * 0.3, shade(BURLAP, 1.1))
        p.blob(x - w * 0.35, y - h - 0.12 * M, x + w * 0.35, y - h + 0.08 * M, shade(BURLAP, 0.85))


def maize_field() -> Sprite:
    """A maize farmstead of the Corn Belt at the back of its field: a two-storey farmhouse of
    straw clapboard with a porch and a Gothic cross gable, a windmill pump over its stock tank, a
    long slatted corn crib on piers packed with golden cobs, a round crib heaped over its top
    with cobs, a red wagon heaped with cobs with its track running off into the field, sacks of
    shelled maize by the porch steps, and four rows of standing maize, taller than a man and
    tasselled in pale gold, watched over by a scarecrow."""
    p = Painter(48, 34, (24, 24))
    rng = random.Random(1205)
    _worn_ground(p, [(2.0, -1.0, 7, 4), (9, 2, 6, 3)])
    _cart_ruts(p, [(13.5, 3.6), (16, 3.2), (19, 2.2)])
    _windpump(p, 3.5, 6.8)
    _corn_belt_house(p, -8, 1.5, rng)
    _corn_crib(p, 5.5, 7.0, rng)
    _stock_tank(p, 5.0, 4.6, (3.5, 6.8))
    rows = [(-5.0, -10.5, -3.6), (-6.0, -11.5, -4.2), (-7.0, -11.2, -5.0), (-8.0, -10.4, -6.2)]
    _maize_rows(p, rows, rng)
    _scarecrow(p, -4.4, -8.8)
    _grain_sacks(p, [(-1.6, -2.2), (-1.0, -2.6), (-2.2, -2.9)])
    _round_crib(p, 4.5, 2.0, rng)
    _dropped_cobs(p, [(6.0, -0.6), (9.0, 1.4)], rng)
    _cob_wagon(p, 9.5, 2.8, rng)
    return p.sprite()


SAUCER_METAL: RGB = (194, 200, 210)
SAUCER_UNDERSIDE: RGB = (98, 104, 118)
SAUCER_GLASS: RGB = (104, 188, 208)
SAUCER_BEAM: RGB = (204, 244, 255)
SAUCER_LIGHTS: tuple[RGB, ...] = (
    (255, 72, 58),
    (255, 200, 64),
    (96, 236, 112),
    (84, 204, 255),
    (240, 104, 232),
)


def _arc(
    x: float, y: float, rx: float, ry: float, start: float, end: float, steps: int = 24
) -> list[Point]:
    """Points along an ellipse round (x, y) with radii `rx` and `ry`, from angle `start` to
    `end` in radians, measured clockwise on the screen from the right."""
    return [
        (x + rx * math.cos(a), y + ry * math.sin(a))
        for a in (start + (end - start) * i / steps for i in range(steps + 1))
    ]


def flying_saucer() -> Sprite:
    """A flying saucer 26 m across hovering 9 m over the maize it pressed flat, standing on the
    middle of the flattened disc: a lens of polished metal lit from the top left, darker on its
    underside, a dark band round its rim set with coloured lights, a glass dome on top, and a
    pale beam shining down from its belly onto a glow on the ground."""
    p = Painter(32, 26, (16, 18))
    r, rim = 13 * M, -10.4 * M
    p.soft([(-10 * M, -4.6 * M, 10 * M, 4.6 * M)], SAUCER_BEAM, 0.5, 1.2)
    beam = [(-3.6 * M, -9.2 * M), (3.6 * M, -9.2 * M), *_arc(0, 0, 9 * M, 4.2 * M, 0, math.pi)]
    p.glaze(beam, SAUCER_BEAM, 0.2)
    core = [(-1.8 * M, -9.2 * M), (1.8 * M, -9.2 * M), *_arc(0, 0, 5 * M, 2.3 * M, 0, math.pi)]
    p.glaze(core, SAUCER_BEAM, 0.16)
    belly = [(r, rim), *_arc(0, rim + 1.7 * M, 0.62 * r, 0.31 * r, 0, math.pi), (-r, rim)]
    p.polygon(belly, SAUCER_UNDERSIDE)
    p.glaze([(0, rim), *_arc(0, rim + 1.7 * M, 0.62 * r, 0.31 * r, 0, 0.5 * math.pi)], BLACK, 0.2)
    p.blob(-2.8 * M, rim + 2.2 * M, 2.8 * M, rim + 3.4 * M, SAUCER_BEAM)
    band = 0.7 * M
    p.polygon(_arc(0, rim + band, r, r / 2, 0, 2 * math.pi, 48), shade(SAUCER_METAL, 0.5))
    top_y, top_r = rim - 2.8 * M, 0.4 * r
    steps = 7
    for i in range(steps + 1):
        t = i / steps
        y = rim + (top_y - rim) * t
        rr = r + (top_r - r) * t**0.6
        tone = 0.8 + 0.42 * math.sin(t * math.pi * 0.8)
        p.polygon(_arc(0, y, rr, rr / 2, 0, 2 * math.pi, 48), shade(SAUCER_METAL, tone * 0.72))
        lit = _arc(-0.05 * rr, y - 0.01 * rr, 0.95 * rr, 0.47 * rr, 0, 2 * math.pi, 48)
        p.polygon(lit, shade(SAUCER_METAL, tone))
    lights = 9
    for i in range(lights):
        a = math.pi * (i + 0.5) / lights
        x, y = 0.98 * r * math.cos(a), rim + band / 2 + 0.49 * r * math.sin(a)
        colour = SAUCER_LIGHTS[i % len(SAUCER_LIGHTS)]
        p.soft([(x - 1.2 * M, y - 1.2 * M, x + 1.2 * M, y + 1.2 * M)], colour, 0.5, 0.5)
        p.blob(x - 0.55 * M, y - 0.55 * M, x + 0.55 * M, y + 0.55 * M, colour)
        p.blob(x - 0.3 * M, y - 0.35 * M, x + 0.05 * M, y - 0.05 * M, shade(colour, 1.4))
    dome_r, dome_h = 0.3 * r, 3.4 * M
    dome = [
        *_arc(0, top_y, dome_r, dome_r / 2, 0, math.pi),
        *_arc(0, top_y, dome_r, dome_h, math.pi, 2 * math.pi),
    ]
    p.polygon(dome, SAUCER_GLASS)
    p.glaze(
        [
            *_arc(0, top_y, dome_r, dome_h, 1.62 * math.pi, 2 * math.pi, 12),
            *_arc(0, top_y, dome_r, dome_r / 2, 0, 0.4 * math.pi, 6),
        ],
        BLACK,
        0.3,
    )
    p.blob(
        -0.66 * dome_r, top_y - 0.8 * dome_h, -0.18 * dome_r, top_y - 0.42 * dome_h, (236, 252, 255)
    )
    return p.sprite()
