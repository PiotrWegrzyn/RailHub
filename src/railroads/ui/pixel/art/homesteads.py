"""Farmsteads at the head of their fields (railroads.ui.building_spots), their wings along the
edges of the hex (railroads.ui.pixel.art.yards), built like models on a layout and measured in
metres by the house (parts.METRE): a wheat farm with its thatched barn, granary on staddle stones
and corn ricks; a potato grower's longhouse with its clamp; a flax farm's lone drying shed with
its retting pond; a hop farm with its oast house; and a winegrower's yard closed on three sides
by the house, the press house and the barrel store."""

import math
import random
from itertools import pairwise

from railroads.ui.pixel.art.estates import CAST, WHITE, _end_on_roof, _worn
from railroads.ui.pixel.art.furs_and_cocoa import _cast, _disc, _gable_roof, _oval_glaze
from railroads.ui.pixel.art.homes import (
    Face,
    Frame,
    Slope,
    Wall,
    _boarding,
    _brickwork,
    _caps,
    _casement,
    _door,
    _hall,
    _hood,
    _ledge,
    _pane,
    _rod,
    _roof_plane,
    _rubble,
    _shadow,
    _stack,
)
from railroads.ui.pixel.art.painter import RGB, Painter, Sprite, shade
from railroads.ui.pixel.art.parts import METRE, _bar, _turned
from railroads.ui.pixel.art.yards import (
    LEFT_WING,
    RIGHT_WING,
    SIDE_WING,
    SITE,
    clear_of,
    left_wing,
    right_wing,
    standing,
    yard,
)

M = METRE

STRAW: RGB = (222, 190, 108)
THATCH_GOLD: RGB = (196, 158, 86)
FARM_BRICK: RGB = (172, 90, 64)
SLATE_ROOF: RGB = (88, 94, 108)
BARN_BOARD: RGB = (150, 118, 82)
STADDLE: RGB = (184, 178, 164)
WAGON_BLUE: RGB = (64, 96, 140)
WHEEL_RED: RGB = (176, 66, 44)
SHEAF: RGB = (214, 182, 98)
DOOR_GREEN: RGB = (54, 92, 62)


def _wheel(p: Painter, face: Face, s: float, z: float, radius: float, o: float, paint: RGB) -> None:
    """A spoked cart wheel `radius` across turning in the plane of a wall, its hub `s` along it
    and `z` up, `o` out from it: a dark iron tyre round a painted felloe, twelve spokes and a hub."""
    _disc(p, face, s, z, radius, (54, 50, 48), o)
    _disc(p, face, s, z, radius * 0.86, paint, o + 0.01)
    _disc(p, face, s, z, radius * 0.7, shade(paint, 0.55), o + 0.02)
    for k in range(6):
        t = math.pi * k / 6
        _rod(
            p,
            face,
            (s - radius * 0.72 * math.cos(t), z - radius * 0.72 * math.sin(t)),
            (s + radius * 0.72 * math.cos(t), z + radius * 0.72 * math.sin(t)),
            0.05,
            paint,
            o + 0.03,
        )
    _disc(p, face, s, z, radius * 0.18, shade(paint, 0.8), o + 0.04)


def _thatch(p: Painter, f: Frame, slope: Slope, colour: RGB, rng: random.Random) -> None:
    """The coat of a thatched plane of roof: straws combed down from its ridge to its eave in
    streaks a shade lighter or darker, and the cut line of each course across it."""
    a = 0.06
    while a < slope.length - 0.06:
        reach = slope.reach(a)
        if reach > 0.2:
            tint = shade(colour, rng.uniform(0.82, 1.14))
            top = reach - rng.uniform(0.0, 0.4)
            _bar(p, f.spot(slope.spot(a, 0.05)), f.spot(slope.spot(a, top)), 0.05 * M, tint)
        a += 0.11
    for b in (0.9, 1.9, 2.9):
        lo, hi = slope.span(b)
        if hi - lo > 0.4:
            _bar(
                p,
                f.spot(slope.spot(lo, b)),
                f.spot(slope.spot(hi, b)),
                0.05 * M,
                shade(colour, 0.74),
            )
    _bar(
        p,
        f.spot(slope.spot(0.1, 0.03)),
        f.spot(slope.spot(slope.length - 0.1, 0.03)),
        0.16 * M,
        shade(colour, 0.62),
    )


def _thatched_ridge(p: Painter, f: Frame, slope: Slope, colour: RGB) -> None:
    """A block-cut ridge of thatch along the top of a plane, its lower edge cut in scallops and
    pinned with hazel liggers."""
    (a0, b0), (a1, _) = slope.top[0], slope.top[-1]
    count = max(2, int((a1 - a0) / 0.7))
    for k in range(count):
        s0 = a0 + (a1 - a0) * k / count
        s1 = a0 + (a1 - a0) * (k + 1) / count
        mid = (s0 + s1) / 2
        pts = [
            slope.spot(s0, b0),
            slope.spot(s1, b0),
            slope.spot(s1, b0 - 0.5),
            slope.spot(mid, b0 - 0.85),
            slope.spot(s0, b0 - 0.5),
        ]
        p.polygon([f.spot(q) for q in pts], shade(colour, 0.9))
    for depth in (0.15, 0.4):
        _bar(
            p,
            f.spot(slope.spot(a0 + 0.1, b0 - depth)),
            f.spot(slope.spot(a1 - 0.1, b0 - depth)),
            0.04 * M,
            shade(colour, 1.3),
        )
    _bar(p, f.spot(slope.spot(a0, b0)), f.spot(slope.spot(a1, b0)), 0.2 * M, shade(colour, 1.08))


def _staddle(p: Painter, x: float, y: float) -> None:
    """A staddle stone half a metre high: a tapering stone post under a round cap, so rats
    cannot climb into what stands on it."""
    _turned(p, x, y, [(0, 0.2 * M), (0.42 * M, 0.12 * M)], STADDLE)
    _turned(
        p,
        x,
        y - 0.42 * M,
        [(0, 0.34 * M), (0.12 * M, 0.34 * M)],
        shade(STADDLE, 1.06),
        shade(STADDLE, 1.16),
    )


def _granary(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """A granary 3 by 3.5 m of weatherboards raised on nine staddle stones, under a hipped roof
    of red tiles, its door on its side with a loose stone step before it."""
    long, deep, lift, high = 3.0, 3.5, 0.6, 2.4
    g = f.moved(u, v)
    _cast(p, g, (0, long, 0, deep), lift + high + 1.4)
    for su in (0.2, long / 2, long - 0.2):
        for sv in (deep - 0.2, deep / 2, 0.2):
            _staddle(p, *g.at(su, sv))
    lit, side = _hall(p, g, (0, long, 0, deep), lift, lift + high, BARN_BOARD)
    for face, width in ((lit, long), (side, deep)):
        _boarding(p, Wall(face, width, lift + high), lift, lift + high, BARN_BOARD, rng)
        for s0, s1 in ((0, 0.1), (width - 0.1, width)):
            _pane(p, face, s0, s1, lift, lift + high, shade(BARN_BOARD, 0.8))
    _pane(p, side, 1.2, 2.3, lift + 0.1, lift + 2.0, shade(BARN_BOARD, 0.72))
    _rod(p, side, (1.2, lift + 1.0), (2.3, lift + 1.3), 0.06, shade(BARN_BOARD, 0.55))
    _hall(p, g, (long + 0.5, long + 1.1, 1.3, 2.2), 0, 0.4, STADDLE, shade(STADDLE, 1.12))
    rise, eave = 1.5, 0.3
    k = rise / (deep / 2)
    ze = lift + high - eave * k
    run, reach, wide = long + 2 * eave, deep / 2 + eave, deep + 2 * eave
    inset = min(long, deep) / 2
    hips = ((0.0, 0.0), (inset + eave, reach), (run - inset - eave, reach), (run, 0.0))
    ends = ((0.0, 0.0), (reach, inset + eave), (wide, 0.0))
    front = Slope((-eave, -eave, ze), (1, 0), (0, 1), k, run, hips)
    right = Slope((long + eave, -eave, ze), (0, 1), (-1, 0), k, wide, ends)
    _roof_plane(p, g, right, shade((168, 76, 54), 0.8), "plain", rng)
    _roof_plane(p, g, front, (168, 76, 54), "plain", rng)
    _caps(p, g, front, (150, 68, 50))
    _caps(p, g, right, shade((150, 68, 50), 0.8))


def _rick(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """A round corn rick of wheat sheaves 4 m across stacked butts out on staddle stones, under a
    cone of thatch tied down with a straw finial at its top."""
    x, y = f.at(u, v)
    r, lift, body, cone = 2.0 * M, 0.55 * M, 2.2 * M, 2.0 * M
    _oval_glaze(p, x - r * 1.1, y - r * 0.45, x + r * 1.6, y + r * 0.7, CAST, 0.25)
    for k in range(7):
        t = math.pi * (0.1 + 0.8 * k / 6)
        _staddle(p, x + 0.8 * r * math.cos(t), y + 0.4 * r * math.sin(t))
    _turned(p, x, y - lift, [(0, r * 0.94), (body * 0.5, r), (body, r * 1.02)], SHEAF)
    for row in range(5):
        h = lift + body * (row + 0.5) / 5
        for k in range(9):
            t = math.pi * (0.08 + 0.84 * k / 8) + (0.08 if row % 2 else 0)
            sx, sy = x + r * 0.98 * math.cos(t), y - h + r * 0.49 * math.sin(t)
            tone = 1.15 if math.cos(t) < 0.3 else 0.8
            p.blob(sx - 0.14 * M, sy - 0.1 * M, sx + 0.14 * M, sy + 0.1 * M, shade(SHEAF, tone))
    top = y - lift - body
    _turned(p, x, top, [(0, r * 1.12), (cone * 0.5, r * 0.6), (cone, 0.08 * M)], THATCH_GOLD)
    for k in range(10):
        t = math.pi * (0.05 + 0.9 * k / 9)
        p.line(
            [(x + r * 1.1 * math.cos(t), top + r * 0.55 * math.sin(t)), (x, top - cone)],
            shade(THATCH_GOLD, 0.8 if k % 2 else 1.1),
        )
    p.line(
        [(x - r * 0.75, top - cone * 0.3), (x + r * 0.75, top - cone * 0.3 + 0.1)],
        shade(THATCH_GOLD, 0.6),
    )
    p.polygon(
        [(x - 0.12 * M, top - cone), (x + 0.12 * M, top - cone), (x, top - cone - 0.6 * M)],
        shade(STRAW, 1.1),
    )


def _harvest_wagon(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """A harvest wagon with its body painted blue and its wheels red, 4 m long, its side rails on
    turned spindles, heaped with sheaves of wheat, its shafts resting on the ground."""
    g = f.moved(u, v)
    long, wide = 4.0, 1.6
    _cast(p, g, (0, long, 0, wide), 1.8, 0.2)
    far = Face(g, 0, wide, True)
    _wheel(p, far, 0.9, 0.6, 0.6, 0.15, WHEEL_RED)
    _wheel(p, far, 3.1, 0.75, 0.75, 0.15, WHEEL_RED)
    lit, _ = _hall(p, g, (0, long, 0, wide), 0.9, 1.25, WAGON_BLUE, shade(SHEAF, 0.8))
    for s in [0.2 + 0.25 * k for k in range(15)]:
        _rod(p, lit, (s, 1.25), (s, 1.7), 0.04, shade(WAGON_BLUE, 1.2))
    _rod(p, lit, (0, 1.7), (long, 1.7), 0.08, WAGON_BLUE)
    for _ in range(16):
        su, sv = rng.uniform(0.2, long - 0.2), rng.uniform(0.2, wide - 0.2)
        x, y = g.at(su, sv, 1.7 + rng.uniform(0.2, 1.1))
        w = 0.4 * M
        p.polygon(
            [
                (x - w, y),
                (x + w, y - 0.2 * M),
                (x + w * 0.8, y + 0.25 * M),
                (x - w * 0.9, y + 0.3 * M),
            ],
            shade(SHEAF, rng.uniform(0.85, 1.15)),
        )
        p.blob(x - w * 0.9, y - 0.1 * M, x - w * 0.5, y + 0.25 * M, shade(SHEAF, 0.7))
    _wheel(p, lit, 0.9, 0.6, 0.6, 0.15, WHEEL_RED)
    _wheel(p, lit, 3.1, 0.75, 0.75, 0.15, WHEEL_RED)
    for dv in (0.3, wide - 0.3):
        _bar(p, g.at(-0.1, dv, 0.95), g.at(-2.2, dv, 0.05), 0.08 * M, shade(WAGON_BLUE, 0.9))


def _wheat_farmhouse(
    p: Painter, f: Frame, u: float, v: float, rng: random.Random, turn: float = 0.0
) -> None:
    """The farmhouse 6 by 9 m, two storeys of soft red brick under a slate roof, white sashes
    in arches of rubbed brick, a green door in a pedimented case turned to the yard, and a tall
    stack at each end of its ridge."""
    long, deep, high, rise = 6.0, 9.0, 5.8, 3.2
    g = Frame(*f.at(u, v), f.turn + turn)
    _cast(p, g, (0, long, 0, deep), high + rise * 0.6)
    gable, front = _hall(p, g, (0, long, 0, deep), 0, high, FARM_BRICK)
    for face, width in ((gable, long), (front, deep)):
        _brickwork(p, Wall(face, width, high), 0, high, FARM_BRICK, rng)
        _pane(p, face, 0, width, 0, 0.5, shade(FARM_BRICK, 0.82))
        _ledge(p, face, 0, width, 3.0, 0.06, 0.1, shade(FARM_BRICK, 1.1))
    door = 4.5
    for s in (1.4, 3.0, 6.0, 7.6):
        _pane(p, front, s - 0.55, s + 0.55, 2.7, 2.9, shade(FARM_BRICK, 1.25))
        _casement(p, front, s, 1.1, 2.7, 0.9, FARM_BRICK, WHITE, bars="sash")
    for s in (1.4, 3.0, door, 6.0, 7.6):
        _pane(p, front, s - 0.55, s + 0.55, 5.1, 5.3, shade(FARM_BRICK, 1.25))
        _casement(p, front, s, 3.6, 5.1, 0.9, FARM_BRICK, WHITE, bars="sash")
    _door(p, front, door, 1.0, 0.2, 2.2, FARM_BRICK, DOOR_GREEN, WHITE, fanlight=True)
    a = front.at
    p.polygon(
        [a(door - 0.75, 3.0, 0.15), a(door + 0.75, 3.0, 0.15), a(door, 3.45, 0.15)],
        front.tone(WHITE),
    )
    for s in (door - 0.68, door + 0.68):
        _rod(p, front, (s, 0.2), (s, 3.0), 0.1, WHITE, 0.12)
    _casement(p, gable, long / 2, 3.6, 5.1, 0.9, FARM_BRICK, WHITE, bars="sash")
    _casement(p, gable, long / 2, 1.1, 2.7, 0.9, FARM_BRICK, WHITE, bars="sash")
    roof = _end_on_roof(
        p,
        g,
        long,
        deep,
        high,
        rise,
        SLATE_ROOF,
        "slate",
        FARM_BRICK,
        rng,
        eave=0.35,
        verge=0.25,
        board=shade(WHITE, 0.9),
    )
    _shadow(p, front, 0, deep, high - 0.45, high, 0.28)
    for v0 in (0.4, deep - 1.1):
        _stack(
            p,
            g,
            roof,
            (long / 2 - 0.4, long / 2 + 0.4, v0, v0 + 0.7),
            high + rise + 1.3,
            FARM_BRICK,
            pots=3,
        )


def _threshing_barn(
    p: Painter, f: Frame, u: float, v: float, rng: random.Random, turn: float = 0.0
) -> None:
    """The threshing barn 13 by 7 m of weathered oak boards on a brick foot under a deep roof of
    golden wheat thatch, a tall gabled porch in the middle of its front with its cart doors
    folded back on the threshing floor and the sheaves stacked in the bays either side."""
    long, deep, high, rise = 13.0, 7.0, 4.0, 4.4
    g = Frame(*f.at(u, v), f.turn + turn)
    _cast(p, g, (0, long, 0, deep), high + rise * 0.6)
    lit, side = _hall(p, g, (0, long, 0, deep), 0, high, BARN_BOARD)
    for face, width in ((lit, long), (side, deep)):
        _pane(p, face, 0, width, 0, 0.6, FARM_BRICK)
        _brickwork(p, Wall(face, width, 0.6), 0, 0.6, FARM_BRICK, rng)
        s = 0.2
        while s < width:
            _rod(p, face, (s, 0.6), (s, high), 0.04, shade(BARN_BOARD, 0.72))
            s += 0.3
        for _ in range(int(width * 2)):
            s0, z0 = rng.uniform(0.1, width - 0.4), rng.uniform(0.7, high - 0.5)
            _pane(
                p,
                face,
                s0,
                s0 + 0.28,
                z0,
                z0 + rng.uniform(0.4, 1.2),
                BARN_BOARD,
                k=rng.choice((0.88, 1.1)),
            )
    for s in (2.2, long - 2.2):
        _pane(p, lit, s - 0.3, s + 0.3, 2.2, 2.7, (40, 32, 28))
    _pane(p, side, deep / 2 - 0.4, deep / 2 + 0.4, 2.6, 3.4, (40, 32, 28))

    def gable_boards(wall: Wall) -> None:
        a = wall.base + 0.1
        s = 0.2
        while s < wall.width:
            top = wall.top(s)
            if top > a:
                _rod(p, wall.face, (s, a), (s, top - 0.05), 0.04, shade(BARN_BOARD, 0.72))
            s += 0.3
        _pane(p, wall.face, deep / 2 - 0.35, deep / 2 + 0.35, high + 1.6, high + 2.2, (40, 32, 28))

    roof = _gable_roof(
        p,
        g,
        long,
        deep,
        high,
        rise,
        THATCH_GOLD,
        "none",
        BARN_BOARD,
        rng,
        eave=0.6,
        verge=0.4,
        dress_gable=gable_boards,
        board=shade(THATCH_GOLD, 0.6),
    )
    _thatch(p, g, roof.planes[0], THATCH_GOLD, rng)
    _thatched_ridge(p, g, roof.planes[0], THATCH_GOLD)
    s0, s1, out, ph = long / 2 - 2.2, long / 2 + 2.2, 2.4, 5.2
    porch = g.moved(s0, -out)
    p_lit, p_side = _hall(p, porch, (0, s1 - s0, 0, out), 0, ph, BARN_BOARD)
    for face, width in ((p_lit, s1 - s0), (p_side, out)):
        _pane(p, face, 0, width, 0, 0.6, FARM_BRICK)
        s = 0.2
        while s < width:
            _rod(p, face, (s, 0.6), (s, ph), 0.04, shade(BARN_BOARD, 0.72))
            s += 0.3
    _pane(p, p_lit, 0.5, s1 - s0 - 0.5, 0, 4.4, (38, 30, 26))
    floor = [
        porch.at(0.5, 0),
        porch.at(s1 - s0 - 0.5, 0),
        porch.at(s1 - s0 - 0.5, 1.5),
        porch.at(0.5, 1.5),
    ]
    p.polygon(floor, (122, 102, 76))
    for k in range(5):
        x, y = porch.at(0.9 + 0.55 * k, 1.8, 0.3 + 0.25 * (k % 2))
        p.blob(x - 0.35 * M, y - 0.5 * M, x + 0.35 * M, y + 0.1 * M, shade(SHEAF, 0.6))
    for edge, sign in ((0.5, -1), (s1 - s0 - 0.5, 1)):
        a0, a1 = (edge - 1.9, edge) if sign < 0 else (edge, edge + 1.9)
        _pane(p, p_lit, a0, a1, 0.05, 4.2, shade(BARN_BOARD, 1.05), 0.06)
        _rod(p, p_lit, (a0 + 0.1, 0.4), (a1 - 0.1, 3.8), 0.12, shade(BARN_BOARD, 0.7), 0.08)
        for z in (0.4, 2.1, 3.8):
            _rod(p, p_lit, (a0 + 0.05, z), (a1 - 0.05, z), 0.14, shade(BARN_BOARD, 0.8), 0.08)
    porch_roof = _end_on_roof(
        p,
        porch,
        s1 - s0,
        out + 2.0,
        ph,
        2.4,
        THATCH_GOLD,
        "none",
        BARN_BOARD,
        rng,
        eave=0.5,
        verge=0.35,
        board=shade(THATCH_GOLD, 0.6),
    )
    _thatch(p, porch, porch_roof.planes[0], shade(THATCH_GOLD, 0.92), rng)


def wheat_farm() -> Sprite:
    """A wheat farm round a yard open to its field: along one edge the farmhouse of soft red
    brick under slate, along the other the long threshing barn of weathered oak under golden
    thatch with its tall porch open on the threshing floor and beyond it a granary raised on
    staddle stones; a round corn rick thatched on staddle stones at the end of each, and before
    the porch a blue harvest wagon with red wheels heaped with sheaves."""
    rng = random.Random(1851)
    p = Painter(64, 52, (32, 36))
    f = SITE
    trodden = (
        (-9.5, 11),
        (-3, 9.5),
        (1.5, 9),
        (3, 11.5),
        (0.5, 15.3),
        (-2.5, 15.3),
        (-4, 14),
        (-9, 14),
    )
    _worn(p, [yard(x, y) for x, y in trodden], 17)
    _threshing_barn(p, f, *right_wing(7.0), rng, RIGHT_WING)
    _granary(p, standing(right_wing(3.5, 14.5), RIGHT_WING), 0, 0, rng)
    _rick(p, f, *yard(16.9, 12.6), rng)
    _harvest_wagon(p, standing(right_wing(9.6, 8.5), RIGHT_WING), 0, 0, rng)
    _wheat_farmhouse(p, f, *left_wing(9.0, clear_of(7.0) + 1.0), rng, LEFT_WING)
    _rick(p, f, *yard(-16.2, 12.8), rng)
    return p.sprite()


LIME_WHITE: RGB = (240, 238, 230)
# A potato's skin, its flesh and its flowers, in the daub, the frames and the window boxes of the
# potato grower's house, the oak of its frame and the shingles of its roof.
POTATO_DAUB: RGB = (236, 196, 120)
CREAM: RGB = (250, 242, 214)
PETAL: RGB = (206, 178, 232)
OAK: RGB = (88, 62, 42)
EARTH_SHINGLE: RGB = (166, 116, 76)
POTATO: RGB = (176, 132, 78)
NEW_POTATO: RGB = (224, 182, 112)
CLAMP_EARTH: RGB = (118, 94, 66)
SACKCLOTH: RGB = (186, 160, 116)
FIELD_STONE: RGB = (150, 142, 128)


def _timbered_house(
    p: Painter, f: Frame, u: float, v: float, rng: random.Random, turn: float = 0.0
) -> None:
    """The potato grower's house 6.6 by 14 m, the family and their cattle under one steep roof of
    russet shingles, its frame of dark oak filled in with daub as golden as the skin of a
    potato: the dwelling at its back with small windows in cream frames, the door with its step, and
    at its front the wide doors of the byre, with a loft door in the gable and potatoes tipped out
    against the wall."""
    long, deep, high, rise = 6.6, 14.0, 4.0, 4.2
    g = Frame(*f.at(u, v), f.turn + turn)
    _cast(p, g, (0, long, 0, deep), high + rise * 0.6)
    gable, front = _hall(p, g, (0, long, 0, deep), 0, high, POTATO_DAUB)
    for face, width in ((gable, long), (front, deep)):
        for _ in range(int(width * 2)):
            s0, z0 = rng.uniform(0.2, width - 0.6), rng.uniform(0.6, high - 0.4)
            tone = rng.choice((0.93, 1.05))
            _pane(p, face, s0, s0 + rng.uniform(0.3, 0.6), z0, z0 + 0.12, POTATO_DAUB, k=tone)
        _pane(p, face, 0, width, 0, 0.45, FIELD_STONE)
        _rubble(p, Wall(face, width, 0.45), 0, 0.45, rng)
        _timbers(p, face, width, 0.45, high)
    _braces(p, front, (0.0, 1.4), 0.45, high)
    _braces(p, front, (deep, deep - 1.4), 0.45, high)
    for s in (9.0, 10.9, 12.8):
        _casement(p, front, s, 1.5, 2.8, 0.9, POTATO_DAUB, CREAM, bars="cross", flowers=PETAL)
    _door(p, front, 7.4, 1.0, 0.0, 2.2, POTATO_DAUB, (120, 84, 54), CREAM, planks=True)
    _door(p, front, 3.6, 2.2, 0.0, 2.9, POTATO_DAUB, (104, 74, 50), OAK, planks=True)
    _casement(p, gable, 1.75, 1.5, 2.8, 0.85, POTATO_DAUB, CREAM, bars="cross")
    _casement(p, gable, 4.85, 1.5, 2.8, 0.85, POTATO_DAUB, CREAM, bars="cross")

    def loft(wall: Wall) -> None:
        for z in (high + 0.05, high + 1.7):
            reach = [s for s in (k * 0.1 for k in range(int(long * 10) + 1)) if wall.top(s) > z]
            if reach:
                _rod(p, wall.face, (reach[0], z), (reach[-1], z), 0.2, OAK)
        for s in (0.9, 2.1, long / 2 - 0.75, long / 2 + 0.75, long - 2.1, long - 0.9):
            if wall.top(s) > high + 0.3:
                _rod(p, wall.face, (s, high), (s, wall.top(s) - 0.05), 0.18, OAK)
        _pane(p, wall.face, long / 2 - 0.6, long / 2 + 0.6, high + 0.3, high + 1.55, (96, 70, 48))
        _rod(p, wall.face, (long / 2, high + 0.3), (long / 2, high + 1.55), 0.05, (62, 46, 34))

    roof = _end_on_roof(
        p,
        g,
        long,
        deep,
        high,
        rise,
        EARTH_SHINGLE,
        "plain",
        POTATO_DAUB,
        rng,
        eave=0.6,
        verge=0.35,
        dress_gable=loft,
        board=shade(OAK, 1.1),
    )
    _shadow(p, front, 0, deep, high - 0.5, high, 0.26)
    _stack(
        p,
        g,
        roof,
        (long / 2 - 0.45, long / 2 + 0.45, 9.6, 10.5),
        high + rise + 1.0,
        FIELD_STONE,
        cap=shade(FIELD_STONE, 0.8),
    )


def _timbers(p: Painter, face: Face, width: float, z0: float, z1: float) -> None:
    """The oak frame of a wall `width` metres long from `z0` up to `z1`: its sill, its plate, a rail
    halfway and a post every metre and a half."""
    many = round(width / 1.55)
    for k in range(many + 1):
        s = width * k / many
        s = min(max(s, 0.1), width - 0.1)
        _rod(p, face, (s, z0), (s, z1), 0.2, OAK)
    for z in (z0 + 0.1, (z0 + z1) / 2 + 0.05, z1 - 0.1):
        _rod(p, face, (0, z), (width, z), 0.2, OAK)


def _braces(p: Painter, face: Face, ends: tuple[float, float], z0: float, z1: float) -> None:
    """A brace slanting up from the corner of a frame to its plate."""
    _rod(p, face, (ends[0], z0 + 0.2), (ends[1], z1 - 0.1), 0.18, OAK)


def _potato_heap(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """A heap of new potatoes 3 metres across tipped out on the ground."""
    x, y = f.at(u, v)
    _oval_glaze(p, x - 1.5 * M, y - 0.5 * M, x + 2.2 * M, y + 0.9 * M, CAST, 0.25)
    tubers = []
    for _ in range(190):
        turn, out = rng.uniform(0, math.tau), math.sqrt(rng.random())
        high = 1.15 * (1 - out**1.5) * rng.uniform(0.75, 1.0)
        tubers.append((out * math.sin(turn), out * math.cos(turn), high))
    for down, across, high in sorted(tubers):
        cx, cy = x + across * 1.5 * M, y + down * 0.72 * M - high * M
        r = rng.uniform(0.11, 0.16) * M
        tone = 1.12 - 0.24 * across - 0.18 * (1 - high) + rng.uniform(-0.1, 0.1)
        p.blob(cx - r, cy - r * 0.8, cx + r, cy + r * 0.8, shade(NEW_POTATO, tone * 0.8))
        p.blob(cx - r, cy - r * 0.8, cx + r * 0.7, cy + r * 0.5, shade(NEW_POTATO, tone))


def _clamp(p: Painter, f: Frame, u: float, v: float, long: float, rng: random.Random) -> None:
    """A potato clamp `long` metres along u from (u, v): the crop heaped in a long rounded ridge
    2.4 m wide and 1.3 m high, thatched over with straw and banked with earth, the straw showing
    along its foot and in tufts standing up through its ridge to let it breathe."""
    wide, high = 2.4, 1.3
    g = f.moved(u, v)
    _cast(p, g, (0, long, 0, wide), high, 0.4)
    a = g.at
    steps = 8
    across = [
        (wide / 2 * (1 - math.cos(math.pi * i / steps)), high * math.sin(math.pi * i / steps))
        for i in range(steps + 1)
    ]
    cap = 0.9
    for i in range(steps // 2 - 1, -1, -1):
        (v0, z0), (v1, z1) = across[i], across[i + 1]
        tone = 0.78 + 0.08 * i
        p.polygon(
            [
                a(cap * (1 - z0 / high), v0, z0),
                a(long - cap * (1 - z0 / high), v0, z0),
                a(long - cap * (1 - z1 / high), v1, z1),
                a(cap * (1 - z1 / high), v1, z1),
            ],
            shade(CLAMP_EARTH, tone),
        )
    for i in range(steps):
        (v0, z0), (v1, z1) = across[i], across[i + 1]
        tone = 0.64 + 0.03 * i
        p.polygon(
            [
                a(long - cap * (1 - z0 / high), v0, z0),
                a(long, wide / 2, 0),
                a(long - cap * (1 - z1 / high), v1, z1),
            ],
            shade(CLAMP_EARTH, tone),
        )
    for _ in range(int(long * 4)):
        t, i = rng.uniform(0.15, 0.85), rng.randint(0, steps // 2)
        vv, zz = across[i]
        x0, y0 = a(long * t, vv, zz)
        p.blob(
            x0 - 0.18 * M,
            y0 - 0.06 * M,
            x0 + 0.18 * M,
            y0 + 0.06 * M,
            shade(CLAMP_EARTH, rng.choice((0.8, 1.12, 1.22))),
        )
    for k in range(14):
        t = 0.05 + 0.9 * k / 13
        x0, y0 = a(long * t, 0.05, 0.02)
        p.line([(x0, y0), (x0 + 0.15 * M, y0 - 0.32 * M)], shade(STRAW, 0.85 + 0.15 * (k % 2)))
    for t in (0.22, 0.5, 0.78):
        x, y = a(long * t, wide / 2, high)
        p.polygon(
            [
                (x - 0.2 * M, y + 0.05 * M),
                (x - 0.08 * M, y - 0.8 * M),
                (x + 0.1 * M, y - 0.85 * M),
                (x + 0.22 * M, y + 0.05 * M),
            ],
            STRAW,
            shade(STRAW, 0.7),
        )


def _well_sweep(p: Painter, f: Frame, u: float, v: float) -> None:
    """A well with a sweep: a square curb of planks over the shaft, a forked post beside it
    holding a long pole on a pivot, a stone weight on its short end and a bucket hung by a rod
    from its long end over the well."""
    g = f.moved(u, v)
    wood = (128, 98, 68)
    _cast(p, g, (0, 1.2, 0, 1.2), 1.0, 0.3)
    lit, side = _hall(p, g, (0, 1.2, 0, 1.2), 0, 0.9, wood, (40, 44, 52))
    for face in (lit, side):
        for z in (0.3, 0.6):
            _rod(p, face, (0, z), (1.2, z), 0.04, shade(wood, 0.7))
    px, py = g.at(2.4, 0.6)
    pivot = (px, py - 3.2 * M)
    _bar(p, (px, py), pivot, 0.16 * M, wood)
    for side in (-1, 1):
        _bar(
            p, (px + side * 0.25 * M, pivot[1] - 0.35 * M), (px, pivot[1] + 0.1 * M), 0.08 * M, wood
        )
    wx, wy = g.at(0.6, 0.6, 0.9)
    tip = (wx, wy - 5.4 * M)
    tail = (pivot[0] + (pivot[0] - tip[0]) * 0.45, pivot[1] + (pivot[1] - tip[1]) * 0.45)
    _bar(p, tail, tip, 0.13 * M, (176, 164, 140))
    p.blob(
        tail[0] - 0.35 * M, tail[1] - 0.25 * M, tail[0] + 0.3 * M, tail[1] + 0.25 * M, FIELD_STONE
    )
    _bar(p, tip, (wx, wy - 0.9 * M), 0.04 * M, shade(wood, 0.8))
    _turned(p, wx, wy - 0.5 * M, [(0, 0.16 * M), (0.3 * M, 0.2 * M)], (150, 152, 156))


def _potato_cart(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """A two-wheeled tip cart with a box body of planks heaped with potatoes, tipped back a
    little on its axle, its shafts propped on a trestle."""
    g = f.moved(u, v)
    long, wide = 2.2, 1.4
    _cast(p, g, (0, long, 0, wide), 1.4, 0.2)
    lit, _ = _hall(p, g, (0, long, 0, wide), 0.5, 1.15, (132, 98, 66), shade(POTATO, 0.8))
    for z in (0.7, 0.92):
        _rod(p, lit, (0, z), (long, z), 0.03, (96, 70, 48))
    for _ in range(20):
        x, y = g.at(
            rng.uniform(0.15, long - 0.15),
            rng.uniform(0.15, wide - 0.15),
            1.15 + rng.uniform(0.0, 0.25),
        )
        r = 0.12 * M
        p.blob(x - r, y - r * 0.8, x + r, y + r * 0.8, shade(POTATO, rng.uniform(0.8, 1.15)))
    _wheel(p, lit, long / 2, 0.55, 0.55, 0.12, (120, 88, 60))
    for dv in (0.25, wide - 0.25):
        _bar(p, g.at(0, dv, 0.8), g.at(-1.8, dv, 0.7), 0.07 * M, (120, 88, 60))
    x, y = g.at(-1.7, wide / 2)
    _bar(p, (x - 0.4 * M, y + 0.2 * M), (x, y - 0.7 * M), 0.05 * M, (96, 72, 52))
    _bar(p, (x + 0.4 * M, y - 0.2 * M), (x, y - 0.7 * M), 0.05 * M, (96, 72, 52))


def _potato_sacks(p: Painter, f: Frame, spots: list[tuple[float, float]]) -> None:
    """Sacks of potatoes standing at `spots`, lumpy with the tubers in them, tied at the neck."""
    for u, v in sorted(spots, key=lambda s: s[0] - s[1]):
        x, y = f.at(u, v)
        h, w = 0.9 * M, 0.32 * M
        p.polygon(
            [
                (x - w, y),
                (x - w * 1.05, y - h * 0.6),
                (x - w * 0.7, y - h),
                (x + w * 0.7, y - h),
                (x + w * 1.05, y - h * 0.55),
                (x + w, y),
            ],
            SACKCLOTH,
            shade(SACKCLOTH, 0.6),
        )
        p.blob(x - w * 0.8, y - h * 0.8, x - w * 0.05, y - h * 0.25, shade(SACKCLOTH, 1.1))
        p.blob(x + w * 0.1, y - h * 0.55, x + w * 0.8, y - h * 0.1, shade(SACKCLOTH, 0.86))
        _bar(
            p,
            (x - w * 0.35, y - h * 0.95),
            (x + w * 0.35, y - h * 0.95),
            0.05 * M,
            shade(SACKCLOTH, 0.55),
        )


def _potato_basket(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """A low round wicker basket of new potatoes."""
    x, y = f.at(u, v)
    _turned(p, x, y, [(0, 0.3 * M), (0.3 * M, 0.36 * M)], (172, 130, 76))
    for _ in range(6):
        dx, dy = rng.uniform(-0.24, 0.24) * M, rng.uniform(-0.12, 0.04) * M
        r = 0.1 * M
        p.blob(
            x + dx - r,
            y - 0.32 * M + dy - r * 0.8,
            x + dx + r,
            y - 0.32 * M + dy + r * 0.8,
            shade(POTATO, rng.uniform(0.85, 1.15)),
        )


def potato_farm() -> Sprite:
    """A potato farm at the head of its field: along one edge the half-timbered house, the family and
    their cattle under one steep roof, its walls the gold of a potato's skin; along the other two long
    clamps of potatoes thatched with straw and banked with earth; in the yard a great heap of them
    before the byre, a tip cart, sacks and baskets, and a well with its sweep."""
    rng = random.Random(1845)
    p = Painter(64, 52, (32, 36))
    f = SITE
    trodden = ((-4, 8.5), (0, 8.5), (4, 11), (4, 15.3), (-6, 15.3), (-10, 13.5), (-9, 11), (-5, 10))
    _worn(p, [yard(x, y) for x, y in trodden], 19)
    _clamp(p, standing(right_wing(3.0, 9.0), RIGHT_WING), 0, 0, 10.0, rng)
    _clamp(p, standing(right_wing(6.8, 11.5), RIGHT_WING), 0, 0, 8.0, rng)
    _well_sweep(p, f, *yard(3.4, 7.2))
    _timbered_house(p, f, *left_wing(14.0, 1.0), rng, LEFT_WING)
    _potato_heap(p, f, *yard(-4.2, 13.4), rng)
    _potato_cart(p, standing(yard(0.4, 13.0), RIGHT_WING), 0, 0, rng)
    _potato_sacks(
        p, f, [yard(x, y) for x, y in ((-1.2, 9.0), (-0.6, 9.4), (0.0, 9.1), (-0.4, 8.6))]
    )
    for x, y in ((-6.9, 14.4), (-6.0, 14.9)):
        _potato_basket(p, f, *yard(x, y), rng)
    return p.sprite()


# The blue wash of the flax farm's cottage and shed, like flax in flower, their doors and shutters and
# the shingles of their roofs.
FLAX_BLUE: RGB = (126, 158, 220)
DEEP_BLUE: RGB = (58, 88, 152)
BLUE_SHINGLE: RGB = (92, 112, 152)
BLUE_BOARD: RGB = (112, 138, 186)
CLOTH: RGB = (250, 248, 240)
FLAX_STRAW: RGB = (206, 192, 140)
RETTED: RGB = (150, 136, 100)
LINEN: RGB = (214, 208, 188)
POND: RGB = (86, 112, 104)


def _flax_shed(
    p: Painter, f: Frame, u: float, v: float, rng: random.Random, turn: float = 0.0
) -> None:
    """The drying shed 10 by 5 m where the retted flax dries before it is broken and scutched:
    walls of spaced blue boards the wind blows through on a white foot, wide doors open on bundles
    of flax stood up inside, under a roof of blue-grey shingles."""
    long, deep, high, rise = 10.0, 5.0, 3.6, 2.6
    g = Frame(*f.at(u, v), f.turn + turn)
    _cast(p, g, (0, long, 0, deep), high + rise * 0.6)
    lit, side = _hall(p, g, (0, long, 0, deep), 0, high, (52, 44, 38))
    inside = Face(g, 0, 1.6, True)
    for s in [0.4 + 0.42 * k for k in range(23)]:
        x, y = inside.at(s, 0)
        tone = rng.uniform(0.6, 0.8)
        p.polygon(
            [
                (x - 0.18 * M, y),
                (x - 0.02 * M, y - 1.7 * M),
                (x + 0.06 * M, y - 1.7 * M),
                (x + 0.2 * M, y),
            ],
            shade(FLAX_STRAW, tone),
        )
    for face, width in ((lit, long), (side, deep)):
        _pane(p, face, 0, width, 0, 0.5, LIME_WHITE)
        z = 0.65
        while z < high - 0.1:
            _pane(p, face, 0, width, z, z + 0.16, BLUE_BOARD)
            _rod(p, face, (0, z + 0.16), (width, z + 0.16), 0.03, shade(BLUE_BOARD, 0.7))
            z += 0.3
        for s in (0.1, width / 2, width - 0.1):
            _rod(p, face, (s, 0.5), (s, high), 0.14, WHITE)
    d0, d1 = 3.6, 6.4
    _pane(p, lit, d0, d1, 0, 3.0, (44, 36, 30))
    for s in [d0 + 0.2 + 0.32 * k for k in range(8)]:
        x, y = lit.at(s, 0, -0.6)
        p.polygon(
            [
                (x - 0.18 * M, y),
                (x - 0.02 * M, y - 1.8 * M),
                (x + 0.06 * M, y - 1.8 * M),
                (x + 0.2 * M, y),
            ],
            shade(FLAX_STRAW, rng.uniform(0.75, 0.95)),
        )
    for edge, sign in ((d0, -1), (d1, 1)):
        a0, a1 = (edge - 1.4, edge) if sign < 0 else (edge, edge + 1.4)
        _pane(p, lit, a0, a1, 0.05, 3.0, DEEP_BLUE, 0.06)
        _rod(p, lit, (a0 + 0.08, 0.4), (a1 - 0.08, 2.7), 0.1, shade(WHITE, 0.94), 0.08)
    _gable_roof(
        p,
        g,
        long,
        deep,
        high,
        rise,
        BLUE_SHINGLE,
        "plain",
        BLUE_BOARD,
        rng,
        eave=0.4,
        verge=0.3,
    )


def _blue_cottage(
    p: Painter, f: Frame, u: float, v: float, rng: random.Random, turn: float = 0.0
) -> None:
    """The flax grower's cottage 6 by 11.5 m, washed the blue of flax in flower over a white foot,
    with white corners and white frames to its small windows, deep blue shutters and door, boxes of
    blue and white flowers, and a steep roof of blue-grey shingles with a white chimney."""
    long, deep, high, rise = 6.0, 11.5, 3.1, 4.0
    g = Frame(*f.at(u, v), f.turn + turn)
    _cast(p, g, (0, long, 0, deep), high + rise * 0.6)
    gable, front = _hall(p, g, (0, long, 0, deep), 0, high, FLAX_BLUE)
    for face, width in ((gable, long), (front, deep)):
        for _ in range(int(width * 2)):
            s0, z0 = rng.uniform(0.3, width - 0.8), rng.uniform(0.7, high - 0.3)
            tone = rng.choice((0.95, 1.05))
            _pane(p, face, s0, s0 + rng.uniform(0.3, 0.7), z0, z0 + 0.1, FLAX_BLUE, k=tone)
        _pane(p, face, 0, width, 0, 0.55, WHITE)
        _pane(p, face, 0, width, high - 0.22, high, WHITE)
        for s0 in (0.0, width - 0.3):
            _pane(p, face, s0, s0 + 0.3, 0.5, high, WHITE)
    for s in (1.9, 3.9, 7.7, 9.7):
        _casement(
            p,
            front,
            s,
            1.15,
            2.35,
            0.8,
            FLAX_BLUE,
            WHITE,
            bars="cross",
            shutters=DEEP_BLUE,
            flowers=CLOTH,
        )
    _door(p, front, 5.8, 1.05, 0.0, 2.25, FLAX_BLUE, DEEP_BLUE, WHITE)
    _hood(p, front, 5.8, 2.45, BLUE_SHINGLE, WHITE)
    for s in (1.6, 4.4):
        _casement(p, gable, s, 1.15, 2.35, 0.8, FLAX_BLUE, WHITE, bars="cross", shutters=DEEP_BLUE)

    def loft(wall: Wall) -> None:
        _casement(p, wall.face, long / 2, high + 0.9, high + 1.9, 0.8, FLAX_BLUE, WHITE)

    roof = _end_on_roof(
        p,
        g,
        long,
        deep,
        high,
        rise,
        BLUE_SHINGLE,
        "plain",
        FLAX_BLUE,
        rng,
        eave=0.45,
        verge=0.3,
        dress_gable=loft,
        board=WHITE,
    )
    _shadow(p, front, 0, deep, high - 0.4, high, 0.24)
    _stack(
        p,
        g,
        roof,
        (long / 2 - 0.4, long / 2 + 0.4, 6.6, 7.4),
        high + rise + 0.9,
        LIME_WHITE,
        cap=shade(LIME_WHITE, 0.8),
        courses=False,
    )


def _bleaching(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """Lengths of new linen pegged out side by side on the grass to bleach in the sun."""
    g = f.moved(u, v)
    long, wide = 6.4, 0.72
    for n in range(4):
        v0 = n * 1.05
        edge = [0.03 * math.sin(k * 1.7 + n * 2) for k in range(9)]
        top = [g.at(long * k / 8, v0 + wide + edge[k]) for k in range(9)]
        foot = [g.at(long * k / 8, v0 + edge[8 - k]) for k in range(9)]
        shadow = [(x + 0.05 * M, y + 0.08 * M) for x, y in foot]
        p.polygon([*shadow, *reversed(top)], (70, 92, 52))
        p.polygon([*foot, *reversed(top)], shade(CLOTH, 0.97 - 0.02 * n))
        for k in range(1, 8):
            tone = shade(CLOTH, 0.88 if k % 2 else 0.94)
            _bar(
                p,
                g.at(long * k / 8, v0 + 0.05),
                g.at(long * k / 8, v0 + wide - 0.05),
                0.05 * M,
                tone,
            )
        for s in (0.0, long):
            x, y = g.at(s, v0 + wide / 2)
            _bar(p, (x, y), (x, y - 0.22 * M), 0.08 * M, (120, 92, 62))


def _retting_pond(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """A retting pond 5 by 2.6 m dug in the yard and edged with stones, bundles of flax laid
    to soak in its brown water weighted down with stones and boards."""
    long, wide = 5.0, 2.6
    a = f.moved(u, v).at
    rim = [a(0, 0), a(long, 0), a(long, wide), a(0, wide)]
    p.polygon(rim, shade(FIELD_STONE, 0.9), shade(FIELD_STONE, 0.6))
    p.polygon(
        [a(0.25, 0.25), a(long - 0.25, 0.25), a(long - 0.25, wide - 0.25), a(0.25, wide - 0.25)],
        POND,
    )
    p.polygon(
        [
            a(0.25, wide - 0.25),
            a(long - 0.25, wide - 0.25),
            a(long - 0.25, wide - 0.5),
            a(0.25, wide - 0.5),
        ],
        shade(POND, 0.7),
    )
    for k in range(int(long / 0.3)):
        s = 0.1 + 0.3 * k
        for t in (0, wide):
            x, y = a(s, t)
            p.blob(
                x - 0.16 * M,
                y - 0.1 * M,
                x + 0.16 * M,
                y + 0.08 * M,
                shade(FIELD_STONE, rng.uniform(0.85, 1.15)),
            )
    for k in range(6):
        su = 0.5 + 0.7 * k
        _bar(
            p,
            a(su, 0.5, 0.05),
            a(su + 0.4, wide - 0.6, 0.05),
            0.4 * M,
            shade(RETTED, rng.uniform(0.85, 1.05)),
        )
    for su in (1.2, 3.2):
        _bar(p, a(su, 0.4, 0.12), a(su + 0.3, wide - 0.4, 0.12), 0.16 * M, (110, 84, 60))
        x, y = a(su + 0.15, wide / 2, 0.2)
        p.blob(x - 0.22 * M, y - 0.22 * M, x + 0.22 * M, y + 0.1 * M, FIELD_STONE)
    _bar(p, a(0.4, 0.3), a(long - 0.4, 0.3), 0.04 * M, shade(POND, 1.5))


def _flax_brake(p: Painter, f: Frame, u: float, v: float) -> None:
    """A flax brake: a trestle of oak with a hinged beam that is brought down on the dried
    stalks to break them, a bundle laid across it and broken shives on the ground."""
    g = f.moved(u, v)
    oak = (122, 92, 62)
    lit, _ = _hall(p, g, (0, 2.0, 0, 0.35), 0.6, 0.85, oak, shade(oak, 1.15))
    for s in (0.2, 1.8):
        _rod(p, lit, (s, 0), (s, 0.65), 0.08, shade(oak, 0.8))
        _rod(p, lit, (s - 0.2, 0), (s + 0.2, 0), 0.06, shade(oak, 0.8))
    _bar(p, g.at(2.0, 0.17, 0.9), g.at(0.2, 0.17, 1.5), 0.12 * M, shade(oak, 1.1))
    _bar(p, g.at(0.6, -0.5, 0.88), g.at(1.4, 0.9, 0.88), 0.16 * M, FLAX_STRAW)
    for k in range(6):
        x, y = g.at(0.3 + 0.3 * k, -0.4 + 0.1 * (k % 3))
        p.blob(x - 0.1 * M, y - 0.04 * M, x + 0.1 * M, y + 0.04 * M, shade(FLAX_STRAW, 0.8))


def _linen_hanks(p: Painter, f: Frame, u: float, v: float) -> None:
    """A rail on two posts hung with hanks of scutched flax, silvery blond, ready for spinning."""
    g = f.moved(u, v)
    face = Face(g, 0, 0, True)
    wood = (120, 92, 64)
    for s in (0.0, 2.4):
        _rod(p, face, (s, 0), (s, 1.8), 0.08, wood)
    _rod(p, face, (-0.1, 1.75), (2.5, 1.75), 0.07, shade(wood, 1.1))
    for k in range(6):
        s = 0.25 + 0.38 * k
        a = face.at
        p.polygon(
            [a(s - 0.1, 1.75), a(s + 0.1, 1.75), a(s + 0.16, 0.8), a(s - 0.14, 0.75)],
            face.tone(LINEN, 1.0 if k % 2 else 0.9),
        )
        _rod(p, face, (s - 0.1, 1.55), (s + 0.12, 1.55), 0.03, shade(LINEN, 0.7))


def flax_farm() -> Sprite:
    """A flax farm at the head of its blue-flowered field, all of it as blue as the flax: along one
    edge the cottage under its steep roof, along the other the drying shed of spaced boards open on
    bundles of flax, and in the yard between them new linen pegged out to bleach on the grass, the
    retting pond where the flax soaks under boards and stones, a brake for breaking it and a rail hung
    with hanks of the silvery fibre."""
    rng = random.Random(1836)
    p = Painter(64, 52, (32, 36))
    f = SITE
    trodden = ((-1, 7.5), (3.5, 7.5), (7.5, 9.5), (6.5, 12), (3.5, 15.3), (0, 15.3), (-1.5, 11))
    _worn(p, [yard(x, y) for x, y in trodden], 23)
    _flax_shed(p, f, *right_wing(5.0, 1.0), rng, RIGHT_WING)
    _linen_hanks(p, standing(right_wing(6.4, 8.0), RIGHT_WING), 0, 0)
    _retting_pond(p, standing(right_wing(9.8, 5.5), RIGHT_WING), 0, 0, rng)
    _blue_cottage(p, f, *left_wing(11.5, clear_of(5.0) + 1.0), rng, LEFT_WING)
    _bleaching(p, standing(yard(-8.8, 15.6), RIGHT_WING), 0, 0, rng)
    _flax_brake(p, standing(yard(-1.0, 13.0), RIGHT_WING), 0, 0)
    return p.sprite()


# The greens of the hop farm: the wash on its brick, the boards and hung tiles of its upper floors, and
# the glazed tiles of its roofs.
HOP_WASH: RGB = (198, 214, 152)
HOP_BOARD: RGB = (146, 180, 104)
HOP_TILE: RGB = (74, 118, 72)
COWL: RGB = (240, 238, 230)
BINE: RGB = (92, 138, 54)
HOPS: RGB = (164, 204, 104)
POCKET: RGB = (210, 196, 160)
HOP_POLE: RGB = (150, 126, 92)


def _bines(p: Painter, face: Face, way: list[tuple[float, float]], rng: random.Random) -> None:
    """Hop bines grown thick along `way`, points along and up a wall: big leaves from deep green in
    their shade to fresh where the light catches them, hung with bunches of pale green cones."""
    leaves, cones = [], []
    for (s0, z0), (s1, z1) in pairwise(way):
        length = math.dist((s0, z0), (s1, z1))
        _rod(p, face, (s0, z0), (s1, z1), 0.08, (150, 128, 88), 0.06)
        for _ in range(round(length / 0.045)):
            t = rng.random()
            s, z = s0 + (s1 - s0) * t, z0 + (z1 - z0) * t
            leaves.append((s + rng.gauss(0, 0.17), max(0.12, z + rng.gauss(0, 0.17))))
        for _ in range(round(length / 0.17)):
            t = rng.random()
            s, z = s0 + (s1 - s0) * t, z0 + (z1 - z0) * t
            if z > 0.8:
                cones.append((s + rng.gauss(0, 0.2), z + rng.gauss(0, 0.2)))
    for s, z in leaves:
        x, y = face.at(s, z, 0.14)
        r = rng.uniform(0.1, 0.17) * M
        tone = face.tone(shade(BINE, rng.uniform(0.6, 1.35)))
        p.blob(x - r, y - r * 0.8, x + r, y + r * 0.8, tone)
    for s, z in cones:
        x, y = face.at(s, z, 0.2)
        r = 0.085 * M
        p.blob(x - r, y - r * 1.3, x + r, y + r * 1.5, face.tone(shade(HOPS, 0.9)))
        p.blob(x - r, y - r * 1.3, x + r * 0.5, y + r * 0.8, face.tone(shade(HOPS, 1.2)))


def _kiln(p: Painter, x: float, y: float, rng: random.Random) -> None:
    """A round oast kiln 5 m across standing on (x, y): walls of brick washed pale green 6 m high with
    a band at their top, a cone of green tiles rising 4.5 m over them, and at its top the white wooden
    cowl that turns its back to the wind, its fan of a vane sticking out behind it."""
    r, wall, roof = 2.5 * M, 6.0 * M, 4.6 * M
    _oval_glaze(p, x - r * 1.05, y - r * 0.45, x + r * 1.7, y + r * 0.7, CAST, 0.25)
    _turned(p, x, y, [(0, r), (wall, r * 0.97)], HOP_WASH)
    for row in range(int(wall / (0.3 * M))):
        h = row * 0.3 * M + 0.15 * M
        for k in range(9):
            t = math.pi * (0.06 + 0.88 * k / 8) + (0.05 if row % 2 else 0)
            if rng.random() < 0.35:
                sx, sy = x + r * 0.98 * math.cos(t), y - h + r * 0.49 * math.sin(t)
                tone = rng.choice((0.85, 1.12)) * (1.0 if math.cos(t) < 0.3 else 0.8)
                p.blob(
                    sx - 0.14 * M,
                    sy - 0.06 * M,
                    sx + 0.14 * M,
                    sy + 0.06 * M,
                    shade(HOP_WASH, tone),
                )
    p.rect(x - 0.6 * M, y - 2.2 * M, x - 0.1 * M, y - 0.05 * M, (52, 40, 34))
    top = y - wall
    _turned(p, x, top, [(0, r * 1.06), (roof * 0.55, r * 0.5), (roof, 0.25 * M)], HOP_TILE)
    for k in range(1, 6):
        h = roof * k / 6
        w = r * 1.06 - (r * 1.06 - 0.25 * M) * k / 6
        pts = [
            (x + w * math.cos(t), top - h + w * 0.5 * math.sin(t))
            for t in [math.pi * i / 10 for i in range(11)]
        ]
        p.line(pts, shade(HOP_TILE, 0.72))
    cx, cy = x, top - roof
    body = [
        (cx - 0.45 * M, cy + 0.1 * M),
        (cx - 0.45 * M, cy - 1.0 * M),
        (cx + 0.1 * M, cy - 1.45 * M),
        (cx + 0.55 * M, cy - 1.0 * M),
        (cx + 0.55 * M, cy + 0.1 * M),
    ]
    p.polygon(body, COWL, shade(COWL, 0.6))
    p.polygon(
        [
            (cx + 0.1 * M, cy - 1.45 * M),
            (cx + 0.55 * M, cy - 1.0 * M),
            (cx + 0.55 * M, cy + 0.1 * M),
            (cx + 0.1 * M, cy - 0.2 * M),
        ],
        shade(COWL, 0.78),
    )
    p.polygon(
        [
            (cx - 0.4 * M, cy - 0.9 * M),
            (cx - 0.05 * M, cy - 0.75 * M),
            (cx - 0.05 * M, cy - 0.05 * M),
            (cx - 0.4 * M, cy - 0.2 * M),
        ],
        (46, 40, 38),
    )
    _bar(p, (cx + 0.5 * M, cy - 0.7 * M), (cx + 1.7 * M, cy - 1.2 * M), 0.08 * M, COWL)
    p.polygon(
        [
            (cx + 1.5 * M, cy - 1.7 * M),
            (cx + 1.8 * M, cy - 1.8 * M),
            (cx + 1.85 * M, cy - 0.7 * M),
            (cx + 1.55 * M, cy - 0.6 * M),
        ],
        COWL,
        shade(COWL, 0.6),
    )


def _oast_house(
    p: Painter, f: Frame, u: float, v: float, rng: random.Random, turn: float = 0.0
) -> None:
    """The oast house: a stowage 9 by 6 m where the dried hops cool and are pressed into
    pockets, its ground floor of brick washed pale green, its upper floor of green weatherboards with
    a loading door and hoist turned to the yard, under green tiles, and at its end two round kilns
    with their white cowls."""
    long, deep, high, rise = 9.0, 6.0, 5.6, 3.2
    g = Frame(*f.at(u, v), f.turn + turn)
    _cast(p, g, (0, long, 0, deep), high + rise * 0.6)
    lit, side = _hall(p, g, (0, long, 0, deep), 0, high, HOP_BOARD)
    for face, width in ((lit, long), (side, deep)):
        _pane(p, face, 0, width, 0, 2.6, HOP_WASH)
        _brickwork(p, Wall(face, width, 2.6), 0, 2.6, HOP_WASH, rng)
        _boarding(p, Wall(face, width, high), 2.6, high, HOP_BOARD, rng)
    for s in (1.4, 7.6):
        _casement(p, lit, s, 0.9, 2.1, 0.8, HOP_WASH, WHITE, bars="cross")
    _door(p, lit, 4.5, 1.6, 0.0, 2.3, HOP_WASH, (74, 60, 50), WHITE, planks=True)
    _pane(p, lit, 3.9, 5.1, 3.0, 4.9, (46, 40, 36))
    _pane(p, lit, 3.9, 4.45, 3.0, 4.9, HOP_BOARD, 0.05, 0.9)
    hx, hy = lit.at(4.5, high + 0.6)
    _bar(p, (hx, hy), lit.at(4.5, high + 0.6, 1.4), 0.16 * M, (112, 84, 58))
    _bar(p, lit.at(4.5, high + 0.55, 1.3), lit.at(4.5, 3.3, 1.3), 0.03 * M, (70, 66, 60))
    _gable_roof(
        p,
        g,
        long,
        deep,
        high,
        rise,
        HOP_TILE,
        "plain",
        HOP_BOARD,
        rng,
        eave=0.35,
        verge=0.3,
        board=WHITE,
    )
    _shadow(p, lit, 0, long, high - 0.4, high, 0.26)
    _kiln(p, *g.at(long + 2.4, deep / 2 + 0.3), rng)
    _kiln(p, *g.at(long + 7.6, deep / 2 + 0.3), rng)


def _tile_hung_house(
    p: Painter, f: Frame, u: float, v: float, rng: random.Random, turn: float = 0.0
) -> None:
    """The hop farmer's house 6 by 8.5 m: a ground floor of brick washed pale green, its upper storey
    hung with rounded green tiles, white casements, a door under a little tiled hood turned to the
    yard, hop bines climbing strings up its walls, and a roof of green glazed tiles with a stack at its
    back."""
    long, deep, high, rise = 6.0, 8.5, 5.4, 3.4
    g = Frame(*f.at(u, v), f.turn + turn)
    _cast(p, g, (0, long, 0, deep), high + rise * 0.6)
    gable, front = _hall(p, g, (0, long, 0, deep), 0, high, HOP_WASH)
    for face, width in ((gable, long), (front, deep)):
        _brickwork(p, Wall(face, width, 2.8), 0, 2.8, HOP_WASH, rng)
        _pane(p, face, 0, width, 2.8, high, HOP_BOARD)
        z = 2.9
        row = 0
        while z < high - 0.05:
            s = 0.06 + (0.09 if row % 2 else 0)
            while s < width - 0.1:
                x, y = face.at(s + 0.09, z + 0.03)
                p.blob(
                    x - 0.09 * M,
                    y - 0.05 * M,
                    x + 0.09 * M,
                    y + 0.08 * M,
                    face.tone(HOP_BOARD, rng.choice((0.84, 1.0, 1.12))),
                )
                s += 0.18
            z += 0.16
            row += 1
        _ledge(p, face, 0, width, 2.85, 0.1, 0.1, shade(HOP_WASH, 0.85))
    door = 4.2
    for s in (1.6, 6.6):
        _casement(p, front, s, 1.0, 2.3, 1.1, HOP_WASH, WHITE, bars="cross")
    for s in (1.6, door, 6.6):
        _casement(p, front, s, 3.4, 4.7, 1.1, HOP_BOARD, WHITE, bars="cross")
    _door(p, front, door, 0.95, 0.0, 2.2, HOP_WASH, (60, 74, 64), WHITE)
    _hood(p, front, door, 2.4, HOP_TILE, WHITE)
    _casement(p, gable, long / 2, 3.4, 4.7, 1.0, HOP_BOARD, WHITE, bars="cross")
    _casement(p, gable, long / 2, 1.0, 2.3, 1.0, HOP_WASH, WHITE, bars="cross")
    _bines(p, gable, [(0.3, 0.0), (0.5, 5.2)], rng)
    _bines(p, gable, [(long - 0.5, 0.0), (long - 0.7, 5.1)], rng)
    _bines(p, front, [(2.9, 0.0), (2.75, 2.9), (2.9, 5.2)], rng)
    _bines(p, front, [(8.1, 0.0), (8.0, 5.2)], rng)
    _bines(p, front, [(0.5, 2.9), (2.9, 3.05), (5.4, 2.95), (8.0, 3.05)], rng)
    roof = _end_on_roof(
        p,
        g,
        long,
        deep,
        high,
        rise,
        shade(HOP_TILE, 1.05),
        "plain",
        HOP_TILE,
        rng,
        eave=0.35,
        verge=0.25,
        board=shade(WHITE, 0.9),
    )
    _stack(
        p,
        g,
        roof,
        (long / 2 - 0.4, long / 2 + 0.4, deep - 1.3, deep - 0.6),
        high + rise + 1.1,
        HOP_WASH,
        pots=2,
    )


def _hop_pockets(p: Painter, f: Frame, spots: list[tuple[float, float]]) -> None:
    """Hop pockets, the long sacks the dried hops are pressed into, 2 m tall, stood upright and
    stencilled with the grower's mark."""
    for u, v in sorted(spots, key=lambda s: s[0] - s[1]):
        x, y = f.at(u, v)
        h, w = 2.0 * M, 0.34 * M
        p.polygon(
            [
                (x - w, y),
                (x - w, y - h),
                (x - w * 0.6, y - h - 0.1 * M),
                (x + w * 0.6, y - h - 0.1 * M),
                (x + w, y - h),
                (x + w, y),
            ],
            POCKET,
            shade(POCKET, 0.6),
        )
        p.polygon(
            [(x + w * 0.2, y), (x + w * 0.2, y - h - 0.08 * M), (x + w, y - h), (x + w, y)],
            shade(POCKET, 0.8),
        )
        p.rect(x - w * 0.6, y - h * 0.62, x + w * 0.1, y - h * 0.45, (60, 90, 54))


def _hop_bin(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """A hop bin: a sacking cradle 2.6 m long slung in a frame of poles, heaped with picked
    green hops."""
    g = f.moved(u, v)
    a = g.at
    wood = (140, 112, 78)
    long, wide = 2.6, 0.9
    for su, sv in ((0, 0), (long, 0), (0, wide), (long, wide)):
        x, y = a(su, sv)
        _bar(p, (x, y), a(su, sv, 1.0), 0.06 * M, wood)
    p.polygon(
        [a(0, 0, 0.95), a(long, 0, 0.95), a(long - 0.2, wide / 2, 0.35), a(0.2, wide / 2, 0.35)],
        (186, 170, 132),
        shade((186, 170, 132), 0.6),
    )
    for _ in range(26):
        x, y = a(
            rng.uniform(0.2, long - 0.2), rng.uniform(0.1, wide - 0.1), 0.95 + rng.uniform(0, 0.25)
        )
        r = 0.1 * M
        p.blob(x - r, y - r, x + r, y + r, shade(HOPS, rng.uniform(0.75, 1.15)))
    _bar(p, a(0, 0, 1.0), a(long, 0, 1.0), 0.06 * M, wood)


def _pole_stack(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """Spare hop poles stood up together in a tall cone, tied near their tops."""
    x, y = f.at(u, v)
    _oval_glaze(p, x - 0.6 * M, y - 0.2 * M, x + 1.4 * M, y + 0.4 * M, CAST, 0.22)
    top = (x + 0.05 * M, y - 5.8 * M)
    for k in range(11):
        t = math.pi * (0.05 + 0.9 * k / 10)
        foot = (x + 0.75 * M * math.cos(t) * (1 if k % 2 else -1), y + 0.3 * M * math.sin(t))
        _bar(
            p,
            foot,
            (top[0] + rng.uniform(-0.2, 0.2) * M, top[1] - rng.uniform(0, 0.6) * M),
            0.07 * M,
            shade(HOP_POLE, rng.uniform(0.8, 1.15)),
        )
    _bar(p, (x - 0.15 * M, y - 4.6 * M), (x + 0.2 * M, y - 4.55 * M), 0.08 * M, (90, 76, 58))


def hop_farm() -> Sprite:
    """A hop farm round a yard open to its hop garden, all of it as green as the hops: along one edge
    the farmhouse, washed pale green below and hung with green tiles above, hop bines climbing it;
    along the other the oast house, a stowage with its hoist over the yard and at its end two round
    kilns under cones of green tiles topped by white cowls; hop pockets stood by the stowage door, a
    bin of picked hops in the yard and a tall cone of spare poles beyond the house."""
    rng = random.Random(1878)
    p = Painter(66, 60, (32, 44))
    f = SITE
    trodden = ((-1, 7), (2.5, 7.5), (7.5, 10), (7.5, 12.5), (3, 15.3), (0, 15.3), (-2, 10))
    _worn(p, [yard(x, y) for x, y in trodden], 29)
    _tile_hung_house(p, f, *left_wing(8.5), rng, LEFT_WING)
    _pole_stack(p, f, *yard(-9.0, 8.6), rng)
    _oast_house(p, f, *right_wing(6.0, clear_of(6.0) + 1.0), rng, RIGHT_WING)
    _hop_pockets(
        p, f, [yard(x, y) for x, y in ((8.6, 11.0), (9.3, 11.3), (10.0, 11.6), (9.0, 11.9))]
    )
    _hop_bin(p, standing(yard(-2.5, 11.0), RIGHT_WING), 0, 0, rng)
    return p.sprite()


LIMESTONE: RGB = (232, 220, 194)
WINE_SHUTTER: RGB = (108, 42, 84)
# The purple slate of the Ardennes and of Wales that roofs the winegrower's buildings.
PURPLE_SLATE: RGB = (112, 88, 122)
# Wisteria's flowers, from the deep tips of a bunch to where the light catches it, its leaves and
# its stem.
LILAC: tuple[RGB, RGB, RGB] = ((122, 80, 160), (160, 116, 196), (206, 174, 228))
WISTERIA_LEAF: RGB = (98, 138, 66)
WISTERIA_STEM: RGB = (112, 94, 76)
GRAPE: RGB = (86, 38, 82)
MUST: RGB = (110, 34, 58)
PRESS_OAK: RGB = (104, 76, 52)


def _wisteria(
    p: Painter,
    face: Face,
    way: list[tuple[float, float]],
    rng: random.Random,
    long: float = 0.9,
) -> None:
    """A wisteria in full flower trained over a wall along `way`, points along and up it: its
    twisted grey stem, fresh leaves over it and bunches of lilac flowers, the longest about `long`
    metres, hanging from it one beside another, deep at their tips and in their shade and pale
    where the light catches them."""
    bunches, leaves = [], []
    for (s0, z0), (s1, z1) in pairwise(way):
        _rod(p, face, (s0, z0), (s1, z1), 0.14, WISTERIA_STEM, 0.08)
        length = math.dist((s0, z0), (s1, z1))
        upright = abs(z1 - z0) > abs(s1 - s0)
        for k in range(max(1, round(length / 0.12))):
            t = (k + rng.random()) / max(1, round(length / 0.12))
            s, z = s0 + (s1 - s0) * t, z0 + (z1 - z0) * t
            if z > 0.9:
                leaves.append((s + rng.uniform(-0.2, 0.2), z + rng.uniform(-0.12, 0.3)))
        for k in range(max(1, round(length / 0.36))):
            t = (k + rng.uniform(0.2, 0.8)) / max(1, round(length / 0.36))
            s, z = s0 + (s1 - s0) * t, z0 + (z1 - z0) * t
            if z > 1.1:
                aside = rng.uniform(-0.32, 0.32) if upright else 0.0
                bunches.append((s + aside, z, long * rng.uniform(0.45, 1.0)))
    for s, z in leaves:
        x, y = face.at(s, z, 0.12)
        r = rng.uniform(0.1, 0.17) * M
        tone = face.tone(shade(WISTERIA_LEAF, rng.uniform(0.6, 1.25)))
        p.blob(x - r, y - r * 0.7, x + r, y + r * 0.7, tone)
    for s, z, hang in bunches:
        rows = max(3, round(hang / 0.11))
        for n in range(rows):
            t = n / rows
            wide = 0.2 * (1 - t) ** 0.7 + 0.03
            for side in (1, 0, -1) if t < 0.6 else (0,):
                x, y = face.at(s + side * wide * 0.6, z - 0.04 - hang * t, 0.2)
                r = 0.085 * M
                light = 1.15 - 0.65 * t - 0.3 * side + rng.uniform(-0.25, 0.25)
                colour = LILAC[2 if light > 0.95 else 1 if light > 0.5 else 0]
                p.blob(x - r, y - r, x + r, y + r, face.tone(colour))


def _vigneron_house(
    p: Painter, f: Frame, u: float, v: float, rng: random.Random, turn: float = 0.0
) -> None:
    """The winegrower's house 11 by 6.5 m, two storeys of pale limestone with dressed quoins and
    shutters of dark wine, a wisteria in flower climbing it, along the front between its floors and
    again under the eaves and on round the gable, violets in boxes at the upper windows, a stone
    stair climbing the front to a landing under a little roof at the door of the upper floor, the
    arched cellar door under it, and a roof of purple slate."""
    long, deep, high, rise = 11.0, 6.5, 6.0, 2.6
    g = Frame(*f.at(u, v), f.turn + turn)
    _cast(p, g, (0, long, 0, deep), high + rise * 0.6)
    lit, side = _hall(p, g, (0, long, 0, deep), 0, high, LIMESTONE)
    for face, width in ((lit, long), (side, deep)):
        for z in [0.3 + 0.6 * k for k in range(10)]:
            for s0 in (0.0, width - 0.45):
                if z < high - 0.2:
                    off = 0.15 if int(z / 0.6) % 2 else 0
                    a0 = s0 if s0 == 0 else s0 - off
                    _pane(p, face, a0, a0 + 0.45 + off, z, z + 0.5, shade(LIMESTONE, 1.06))
        for _ in range(int(width * 2)):
            s0, z0 = rng.uniform(0.5, width - 0.9), rng.uniform(0.3, high - 0.4)
            _pane(
                p,
                face,
                s0,
                s0 + rng.uniform(0.3, 0.6),
                z0,
                z0 + 0.25,
                LIMESTONE,
                k=rng.choice((0.9, 0.95, 1.05)),
            )
        _ledge(p, face, -0.05, width + 0.05, high, 0.15, 0.25, shade(LIMESTONE, 1.05))
    for s in (1.4, 3.4):
        _casement(p, lit, s, 1.2, 2.6, 0.9, LIMESTONE, WHITE, bars="cross", shutters=WINE_SHUTTER)
    for s in (1.4, 3.4, 5.6):
        _casement(
            p,
            lit,
            s,
            3.6,
            5.0,
            0.9,
            LIMESTONE,
            WHITE,
            bars="cross",
            shutters=WINE_SHUTTER,
            flowers=LILAC[1],
        )
    for s in (1.6, 4.9):
        _casement(p, side, s, 3.6, 5.0, 0.9, LIMESTONE, WHITE, bars="cross", shutters=WINE_SHUTTER)
        _casement(p, side, s, 1.2, 2.6, 0.9, LIMESTONE, WHITE, bars="cross", shutters=WINE_SHUTTER)
    _wisteria(p, side, [(0.15, 0.0), (0.2, 3.3), (3.2, 3.4), (6.2, 3.25)], rng)
    _wisteria(p, lit, [(0.35, 0.0), (0.3, 3.3), (2.4, 3.4), (4.9, 3.3), (7.6, 3.4)], rng)
    _wisteria(p, lit, [(4.5, 3.1), (4.45, 5.7)], rng)
    _wisteria(p, lit, [(0.3, 3.1), (0.25, 5.8), (3.6, 5.85), (7.4, 5.8)], rng, 0.7)
    cellar = 8.6
    _pane(p, lit, cellar - 0.8, cellar + 0.8, 0, 1.7, (54, 40, 36))
    x, y = lit.at(cellar, 1.7)
    p.ellipse(x - 0.8 * M, y - 0.55 * M, x + 0.8 * M, y + 0.45 * M, lit.tone((54, 40, 36)))
    _door(p, lit, 9.3, 1.0, 3.2, 2.1, LIMESTONE, WINE_SHUTTER, WHITE)
    steps = 10
    for k in range(steps):
        s = 5.2 + 0.32 * k
        z = 3.2 * (k + 1) / steps
        _hall(p, g, (s, s + 0.36, -1.2, 0), 0, z, shade(LIMESTONE, 0.92), shade(LIMESTONE, 1.08))
    _hall(p, g, (8.4, 10.3, -1.4, 0), 2.95, 3.2, shade(LIMESTONE, 0.95), shade(LIMESTONE, 1.1))
    for s in (8.5, 10.2):
        _hall(p, g, (s - 0.12, s + 0.12, -1.3, -1.06), 0, 2.95, LIMESTONE, LIMESTONE)
        _rod(p, Face(g, 0, -1.25, True), (s, 3.2), (s, 5.2), 0.1, (110, 82, 58))
    lean = Slope((8.1, -1.7, 5.0), (1, 0), (0, 1), 0.4, 2.5, ((0.0, 1.7), (2.5, 1.7)))
    _roof_plane(p, g, lean, shade(PURPLE_SLATE, 1.04), "heather", rng)
    _gable_roof(
        p,
        g,
        long,
        deep,
        high + 0.15,
        rise,
        PURPLE_SLATE,
        "heather",
        LIMESTONE,
        rng,
        eave=0.45,
        verge=0.25,
        board=shade(LIMESTONE, 0.9),
    )
    _shadow(p, lit, 0, long, high - 0.5, high, 0.24)


def _cask(p: Painter, x: float, y: float) -> None:
    """A wine cask a metre long lying on its side with its head to the viewer at (x, y), its oak
    staves bound with black iron hoops."""
    r, back = 0.42 * M, 0.5 * M
    oak = (138, 98, 64)
    p.polygon(
        [(x - r, y - r), (x - r, y - r - back), (x + r, y - r - back), (x + r, y - r)],
        shade(oak, 0.8),
    )
    p.ellipse(x - r, y - 2 * r - back, x + r, y - back, shade(oak, 0.72))
    p.ellipse(x - r, y - 2 * r, x + r, y, oak)
    p.ellipse(x - r * 0.78, y - r * 1.78, x + r * 0.78, y - r * 0.22, shade(oak, 1.12))
    p.line([(x - r * 0.6, y - r), (x + r * 0.6, y - r)], shade(oak, 0.7))
    p.ellipse(x - 0.06 * M, y - r - 0.06 * M, x + 0.06 * M, y - r + 0.06 * M, (40, 36, 34))


def _barrel_store(
    p: Painter, f: Frame, u: float, v: float, rng: random.Random, turn: float = 0.0
) -> None:
    """The barrel store 6.5 by 5 m, its gable end turned to the field: pale limestone with
    dressed quoins under purple slate, a wide arched door of wine-red boards in its gable with a
    round window over it, wisteria in flower over the door, and casks lying on a stone chock before
    it."""
    long, deep, high, rise = 6.5, 5.0, 3.6, 2.2
    g = Frame(*f.at(u, v), f.turn + turn)
    _cast(p, g, (0, long, 0, deep), high + rise * 0.6)
    lit, gable = _hall(p, g, (0, long, 0, deep), 0, high, LIMESTONE)
    for face, width in ((lit, long), (gable, deep)):
        for z in [0.3 + 0.6 * k for k in range(6)]:
            for s0 in (0.0, width - 0.45):
                off = 0.15 if int(z / 0.6) % 2 else 0
                a0 = s0 if s0 == 0 else s0 - off
                _pane(p, face, a0, a0 + 0.45 + off, z, z + 0.5, shade(LIMESTONE, 1.06))
        for _ in range(int(width * 2)):
            s0, z0 = rng.uniform(0.5, width - 0.9), rng.uniform(0.3, high - 0.4)
            _pane(p, face, s0, s0 + rng.uniform(0.3, 0.6), z0, z0 + 0.25, LIMESTONE, k=0.94)
    door = deep / 2
    _pane(p, gable, door - 1.0, door + 1.0, 0, 1.9, WINE_SHUTTER)
    x, y = gable.at(door, 1.9)
    p.ellipse(x - 1.0 * M, y - 0.7 * M, x + 1.0 * M, y + 0.6 * M, gable.tone(WINE_SHUTTER))
    for s in (door - 0.5, door, door + 0.5):
        _rod(p, gable, (s, 0.05), (s, 2.3 if s == door else 2.1), 0.03, shade(WINE_SHUTTER, 0.7))
    _ledge(p, gable, door - 1.15, door + 1.15, 0, 0.08, 0.3, shade(LIMESTONE, 0.9))
    _wisteria(p, gable, [(0.3, 0.0), (0.3, 2.95), (2.5, 3.2), (4.7, 2.95), (4.7, 1.9)], rng)

    def oculus(wall: Wall) -> None:
        cx, cy = wall.face.at(deep / 2, high + 0.8)
        p.ellipse(cx - 0.42 * M, cy - 0.42 * M, cx + 0.42 * M, cy + 0.42 * M, shade(LIMESTONE, 1.1))
        p.ellipse(cx - 0.28 * M, cy - 0.28 * M, cx + 0.28 * M, cy + 0.28 * M, (44, 40, 44))

    _gable_roof(
        p,
        g,
        long,
        deep,
        high + 0.1,
        rise,
        PURPLE_SLATE,
        "heather",
        LIMESTONE,
        rng,
        eave=0.4,
        verge=0.25,
        board=shade(LIMESTONE, 0.9),
        dress_gable=oculus,
    )
    _hall(p, g, (long + 0.5, long + 1.3, 0.4, deep - 0.4), 0, 0.2, (170, 162, 146), (186, 178, 162))
    for k in range(3):
        _cask(p, *g.at(long + 0.9, 0.9 + 1.6 * k, 0.15))


def _beam_press(p: Painter, g: Frame, rng: random.Random) -> None:
    """A beam press inside the press house: a stone basin with the purple cake of crushed
    grapes in it under boards and blocks, the great oak beam running over it from its pivot
    in two posts at the back to the screw at the front, and a stone weight hung from the
    screw."""
    basin = (1.0, 3.6, 2.2, 4.8)
    _hall(p, g, basin, 0, 0.7, (170, 162, 146), MUST)
    _hall(p, g, (1.4, 3.2, 2.6, 4.4), 0.7, 1.3, shade(MUST, 1.1), shade(PRESS_OAK, 1.1))
    for k in range(3):
        _hall(
            p,
            g,
            (1.5, 3.1, 2.7 + 0.55 * k, 3.15 + 0.55 * k),
            1.3,
            1.6,
            PRESS_OAK,
            shade(PRESS_OAK, 1.15),
        )
    for sv in (0.4, 0.9):
        _hall(p, g, (2.0, 2.6, sv, sv + 0.3), 0, 3.2, PRESS_OAK, shade(PRESS_OAK, 1.1))
    _bar(p, g.at(2.3, 0.6, 2.6), g.at(2.3, 7.2, 1.7), 0.6 * M, PRESS_OAK)
    _bar(p, g.at(2.3, 0.6, 2.75), g.at(2.3, 7.2, 1.85), 0.2 * M, shade(PRESS_OAK, 1.3))
    sx, sy = g.at(2.3, 6.9, 2.6)
    _bar(p, (sx, sy), g.at(2.3, 6.9, 0.3), 0.16 * M, (70, 60, 52))
    wx, wy = g.at(2.3, 6.9, 0)
    _turned(
        p, wx, wy, [(0, 0.5 * M), (0.6 * M, 0.5 * M)], (150, 144, 130), shade((150, 144, 130), 1.1)
    )


def _press_house(
    p: Painter, f: Frame, u: float, v: float, rng: random.Random, turn: float = 0.0
) -> None:
    """The press house 5 by 8 m of rough stone under purple slate, open to the yard between stone
    piers on its beam press, a gable with an oculus to the vines grown over with wisteria."""
    long, deep, high, rise = 5.0, 8.0, 4.0, 2.2
    g = Frame(*f.at(u, v), f.turn + turn)
    _cast(p, g, (0, long, 0, deep), high + rise * 0.6)
    back = Face(g, 0, 0, False)
    _pane(p, back, 0, deep, 0, high, shade(LIMESTONE, 0.86))
    _rubble(p, Wall(back, deep, high), 0, high, rng)
    _shadow(p, back, 0, deep, 0, high, 0.42)
    _beam_press(p, g, rng)
    gable, _ = _hall(p, g, (0, long, 0, 0.3), 0, high, shade(LIMESTONE, 0.95))
    _rubble(p, Wall(gable, long, high), 0, high, rng)
    _wisteria(p, gable, [(0.3, 0.0), (0.25, 2.9), (2.3, 3.3), (4.8, 3.1)], rng)
    _hall(p, g, (long - 0.5, long, deep - 0.6, deep), 0, high, shade(LIMESTONE, 0.95))
    front = Face(g, long, 0, False)
    for s in (0.0, deep / 2 - 0.3):
        _hall(p, g, (long - 0.5, long, s, s + 0.6), 0, high, LIMESTONE, LIMESTONE)
    _rod(p, front, (0, high - 0.25), (deep, high - 0.25), 0.4, PRESS_OAK)

    def oculus(wall: Wall) -> None:
        _rubble(p, wall, high, wall.apex or high, rng)
        _disc(p, wall.face, long / 2, high + 0.9, 0.42, shade(LIMESTONE, 1.1))
        _disc(p, wall.face, long / 2, high + 0.9, 0.3, (54, 40, 36))

    _end_on_roof(
        p,
        g,
        long,
        deep,
        high,
        rise,
        shade(PURPLE_SLATE, 0.95),
        "heather",
        LIMESTONE,
        rng,
        eave=0.4,
        verge=0.25,
        dress_gable=oculus,
        board=shade(LIMESTONE, 0.85),
    )


def _grape_tub(p: Painter, x: float, y: float, rng: random.Random, big: float = 1.0) -> None:
    """A wooden harvest tub of staves bound with hoops, heaped with dark grapes."""
    r = 0.45 * M * big
    _turned(p, x, y, [(0, r * 0.85), (0.7 * M * big, r)], (150, 110, 70))
    for h in (0.2, 0.5):
        pts = [
            (x + r * 0.95 * math.cos(t), y - h * M * big + r * 0.47 * math.sin(t))
            for t in [math.pi * i / 8 for i in range(9)]
        ]
        p.line(pts, (70, 62, 58))
    top = y - 0.7 * M * big
    p.ellipse(x - r, top - r * 0.5, x + r, top + r * 0.5, MUST)
    for _ in range(int(9 * big)):
        dx, dy = rng.uniform(-0.75, 0.75) * r, rng.uniform(-0.5, 0.2) * r
        q = 0.11 * M
        p.blob(
            x + dx - q, top + dy - q, x + dx + q, top + dy + q, shade(GRAPE, rng.uniform(0.8, 1.3))
        )


def _vintage_cart(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """A two-wheeled vintage cart carrying a great tub heaped with the grapes, its shafts down."""
    g = f.moved(u, v)
    long, wide = 2.4, 1.5
    _cast(p, g, (0, long, 0, wide), 1.8, 0.2)
    wood = (138, 104, 70)
    lit, _ = _hall(p, g, (0, long, 0, wide), 0.75, 0.95, wood, shade(wood, 1.12))
    _grape_tub(p, *g.at(long / 2, wide / 2, 0.95), rng, 1.6)
    _wheel(p, lit, long / 2, 0.6, 0.6, 0.12, shade(wood, 0.9))
    for dv in (0.25, wide - 0.25):
        _bar(p, g.at(0, dv, 0.85), g.at(-1.8, dv, 0.05), 0.07 * M, shade(wood, 0.9))


def _hotte(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """A hotte, the tall wicker basket a picker carries the grapes in on his back, stood on the
    ground full of them."""
    x, y = f.at(u, v)
    wicker = (170, 128, 74)
    p.polygon(
        [
            (x - 0.2 * M, y),
            (x + 0.2 * M, y),
            (x + 0.32 * M, y - 1.0 * M),
            (x - 0.32 * M, y - 1.0 * M),
        ],
        wicker,
        shade(wicker, 0.6),
    )
    for h in (0.3, 0.6, 0.85):
        p.line(
            [(x - 0.2 * M - 0.12 * M * h, y - h * M), (x + 0.2 * M + 0.12 * M * h, y - h * M)],
            shade(wicker, 0.7),
        )
    for _ in range(5):
        dx = rng.uniform(-0.22, 0.22) * M
        q = 0.1 * M
        p.blob(
            x + dx - q,
            y - 1.08 * M - q,
            x + dx + q,
            y - 1.08 * M + q,
            shade(GRAPE, rng.uniform(0.8, 1.3)),
        )


def vineyard_farm() -> Sprite:
    """A winegrower's yard closed on three sides, open to the vines, its buildings roofed in purple
    slate and hung with wisteria in flower: along one edge the house, two storeys of pale limestone
    with dark wine shutters, a stone stair to the door of its upper floor with the arched cellar
    door under it; along the other the stone press house open to the yard on its great beam press,
    and from its end the barrel store running down to the field with its gable to it; in the
    yard a cart with a tub heaped with grapes, harvest tubs and the pickers' tall baskets."""
    rng = random.Random(1855)
    p = Painter(64, 52, (32, 36))
    f = SITE
    trodden = ((-4, 8.5), (1, 8.5), (5, 11), (4, 15.3), (-3, 15.3), (-4.3, 12))
    _worn(p, [yard(x, y) for x, y in trodden], 31)
    _press_house(p, f, *left_wing(8.0), rng, LEFT_WING)
    _vigneron_house(p, f, *right_wing(6.5, clear_of(5.0) + 1.0), rng, RIGHT_WING)
    _barrel_store(p, standing(yard(-9.4, 8.4), SIDE_WING), 0, 0, rng)
    for x, y in ((-2.5, 10.0), (-1.8, 10.5)):
        _grape_tub(p, *f.at(*yard(x, y)), rng)
    _vintage_cart(p, standing(yard(0.5, 11.0), RIGHT_WING), 0, 0, rng)
    for x, y in ((4.5, 13.0), (5.1, 12.7), (4.9, 13.5)):
        _hotte(p, f, *yard(x, y), rng)
    return p.sprite()
