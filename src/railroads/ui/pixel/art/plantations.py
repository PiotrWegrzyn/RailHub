"""Warm-country farmsteads at the back of their fields and groves (railroads.ui.building_spots),
each a yard open to its field between two wings, built like models on a layout and measured in
metres by the house (parts.METRE): a cotton farm with its gin house and screw press, an orange
finca with its packing arcade and water tank, a sugar estate with its windmill and boiling house,
a banana farm with its packing shed, and a date grower's house of mud brick in an oasis."""

import math
import random

from railroads.ui.pixel.art import grounds
from railroads.ui.pixel.art.estates import CAST, SITE, WHITE, _end_on_roof, _worn
from railroads.ui.pixel.art.farms import _basket, _palm
from railroads.ui.pixel.art.furs_and_cocoa import _cast, _disc, _gable_roof, _oval_glaze
from railroads.ui.pixel.art.homes import (
    SHADED,
    Face,
    Frame,
    Slope,
    Wall,
    _band,
    _boarding,
    _casement,
    _door,
    _hall,
    _ledge,
    _pane,
    _rod,
    _roof_plane,
    _rubble,
    _shadow,
)
from railroads.ui.pixel.art.homesteads import _wheel
from railroads.ui.pixel.art.painter import RGB, Painter, Sprite, shade
from railroads.ui.pixel.art.parts import BEAST, METRE, _bar, _turned

M = METRE

WEATHERED: RGB = (150, 140, 124)
SILVER_BOARD: RGB = (170, 164, 150)
COTTON: RGB = (248, 246, 240)
BURLAP: RGB = (196, 172, 126)
TIN_ROOF: RGB = (150, 152, 150)
PRESS_TIMBER: RGB = (118, 92, 64)
CHIMNEY_STONE: RGB = (150, 136, 116)


def _arcade(
    p: Painter, face: Face, spans: list[tuple[float, float]], spring: float, colour: RGB
) -> None:
    """Round-headed openings along a wall, one over each of `spans` (s0, s1), their heads
    springing `spring` up, dark with the shade inside."""
    for s0, s1 in spans:
        half = (s1 - s0) / 2
        mid = (s0 + s1) / 2
        _pane(p, face, s0, s1, 0, spring, colour)
        arc = [
            face.at(mid + half * math.cos(t), spring + half * 0.9 * math.sin(t))
            for t in [math.pi * k / 10 for k in range(11)]
        ]
        p.polygon(arc, face.tone(colour))


def _dogtrot_house(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """The cotton grower's dogtrot house 5.5 by 12 m: two pens of grey weathered boards with an
    open passage between them under one roof of shingles, a porch along its front turned to the
    yard on slim posts, and a fieldstone chimney rising up the outside of its gable."""
    long, deep, high, rise = 5.5, 12.0, 3.0, 2.6
    pen, trot = 4.5, 3.0
    g = Frame(*f.at(u, v))
    _cast(p, g, (0, long, 0, deep), high + rise * 0.6)
    inner, side = _hall(p, g, (0, long, pen + trot, deep), 0, high, SILVER_BOARD)
    for face, width in ((inner, long), (side, deep - pen - trot)):
        _boarding(p, Wall(face, width, high), 0.2, high, SILVER_BOARD, rng)
    _door(p, inner, long / 2, 0.9, 0.3, 2.0, SILVER_BOARD, (92, 74, 58), WHITE, planks=True)
    _hall(p, g, (0, long, pen, pen + trot), 0, 0.3, (120, 104, 82), (150, 132, 104))
    gable, front = _hall(p, g, (0, long, 0, pen), 0, high, SILVER_BOARD)
    for face, width in ((gable, long), (front, pen)):
        _boarding(p, Wall(face, width, high), 0.2, high, SILVER_BOARD, rng)
    for s in (1.4, 2.9):
        _casement(p, side, s, 0.9, 2.2, 0.8, SILVER_BOARD, WHITE, bars="sash")
    _casement(p, front, 1.2, 0.9, 2.2, 0.8, SILVER_BOARD, WHITE, bars="sash")
    _door(p, front, 3.2, 0.9, 0.3, 2.0, SILVER_BOARD, (92, 74, 58), WHITE, planks=True)
    _casement(p, gable, 1.2, 0.9, 2.2, 0.8, SILVER_BOARD, WHITE, bars="sash")
    _end_on_roof(
        p,
        g,
        long,
        deep,
        high,
        rise,
        (104, 94, 82),
        "plain",
        SILVER_BOARD,
        rng,
        eave=0.4,
        verge=0.3,
        board=shade(WHITE, 0.9),
    )
    out = 1.8
    _hall(p, g, (long, long + out, 0, deep), 0, 0.3, (120, 104, 82), (150, 132, 104))
    porch = Face(g, long + out - 0.1, 0, False)
    for s in (0.15, 3.0, 6.0, 9.0, deep - 0.15):
        _rod(p, porch, (s, 0.3), (s, high - 0.35), 0.12, WHITE)
    lean = Slope(
        (long + out + 0.2, -0.3, high - 0.45),
        (0, 1),
        (-1, 0),
        0.22,
        deep + 0.6,
        ((0.0, out + 0.2), (deep + 0.6, out + 0.2)),
    )
    _roof_plane(p, g, lean, shade((104, 94, 82), SHADED * 1.05), "seam", rng)
    _band(p, g, [lean.spot(0, 0), lean.spot(deep + 0.6, 0)], 0.14, shade(WHITE, 0.8))
    _hall(
        p,
        g,
        (long / 2 - 0.7, long / 2 + 0.7, -0.8, 0),
        0,
        high + rise + 0.8,
        CHIMNEY_STONE,
        shade(CHIMNEY_STONE, 0.7),
    )
    stone = Face(g, long / 2 - 0.7, -0.8, True)
    _rubble(p, Wall(stone, 1.4, high + rise + 0.8), 0, high + rise + 0.8, rng)


def _gin_house(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """The gin house 10 by 6 m, two storeys of weathered boards on brick piers: below, the
    horse walk under the floor; above, where the gin stands, a loft door with seed cotton
    spilling from it and a hoist beam, under a roof of tin."""
    long, deep, high, rise, lift = 10.0, 6.0, 6.2, 2.4, 1.0
    g = Frame(*f.at(u, v))
    _cast(p, g, (0, long, 0, deep), high + rise * 0.6)
    for su in (0.2, long / 2, long - 0.2):
        for sv in (deep - 0.2, 0.2):
            _hall(
                p,
                g,
                (su - 0.25, su + 0.25, sv - 0.25, sv + 0.25),
                0,
                lift,
                (160, 84, 62),
                (160, 84, 62),
            )
    _hall(p, g, (0.5, long - 0.5, 0.5, deep - 0.5), 0, lift, (44, 38, 34))
    lit, side = _hall(p, g, (0, long, 0, deep), lift, high, WEATHERED)
    for face, width in ((lit, long), (side, deep)):
        s = 0.2
        while s < width:
            _rod(p, face, (s, lift), (s, high), 0.05, shade(WEATHERED, 0.7))
            s += 0.32
        for _ in range(int(width * 1.5)):
            s0, z0 = rng.uniform(0.1, width - 0.4), rng.uniform(lift + 0.2, high - 0.6)
            _pane(
                p,
                face,
                s0,
                s0 + 0.3,
                z0,
                z0 + rng.uniform(0.6, 1.6),
                WEATHERED,
                k=rng.choice((0.88, 1.12)),
            )
    for s in (1.6, 8.4):
        _pane(p, lit, s - 0.45, s + 0.45, 3.2, 4.2, (44, 38, 34))
    _pane(p, lit, 4.2, 5.8, 3.0, 5.4, (44, 38, 34))
    for k in range(6):
        x, y = lit.at(4.4 + 0.25 * k, 3.05 + 0.1 * (k % 2), 0.1)
        p.blob(x - 0.2 * M, y - 0.15 * M, x + 0.2 * M, y + 0.12 * M, COTTON)
    _bar(p, lit.at(5.0, high + 0.4), lit.at(5.0, high + 0.4, 1.3), 0.14 * M, PRESS_TIMBER)
    _bar(p, lit.at(5.0, high + 0.35, 1.2), lit.at(5.0, 1.6, 1.2), 0.03 * M, (70, 66, 60))
    p.blob(*lit.at(4.6, 1.9, 1.2), *lit.at(5.4, 1.3, 1.2), COTTON)
    _pane(p, side, 2.4, 3.6, 3.0, 4.2, (44, 38, 34))
    _gable_roof(
        p,
        g,
        long,
        deep,
        high,
        rise,
        TIN_ROOF,
        "seam",
        WEATHERED,
        rng,
        eave=0.4,
        verge=0.3,
    )
    _shadow(p, lit, 0, long, high - 0.4, high, 0.26)


def _screw_press(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """The cotton screw press: a tall frame of heavy timbers 8 m high round a wooden box where
    the lint is pressed into bales, the great wooden screw rising out of its top through a cap
    of shingles, and the two long sweeps slanting down from the screw to where the mules walk
    round it."""
    g = Frame(*f.at(u, v))
    _cast(p, g, (0, 2.0, 0, 2.0), 8.0, 0.15)
    box = (0.2, 1.8, 0.2, 1.8)
    for su, sv in ((0, 0), (2.0, 0), (0, 2.0), (2.0, 2.0)):
        if (su, sv) == (2.0, 2.0):
            continue
        x, y = g.at(su, sv)
        _bar(p, (x, y), g.at(su, sv, 7.0), 0.28 * M, PRESS_TIMBER)
    lit, side = _hall(p, g, box, 0.3, 2.6, shade(PRESS_TIMBER, 1.15))
    for face in (lit, side):
        for z in (0.9, 1.6, 2.3):
            _rod(p, face, (0, z), (1.6, z), 0.08, shade(PRESS_TIMBER, 0.75))
    x, y = g.at(2.0, 2.0)
    _bar(p, (x, y), g.at(2.0, 2.0, 7.0), 0.28 * M, PRESS_TIMBER)
    _hall(p, g, (-0.2, 2.2, -0.2, 2.2), 6.8, 7.2, PRESS_TIMBER, shade(PRESS_TIMBER, 1.2))
    sx, sy = g.at(1.0, 1.0, 7.2)
    top = g.at(1.0, 1.0, 9.2)
    _bar(p, (sx, sy), g.at(1.0, 1.0, 2.6), 0.5 * M, (150, 116, 78))
    for k in range(10):
        h = 2.8 + 0.42 * k
        a = g.at(1.0, 1.0, h)
        p.line(
            [(a[0] - 0.25 * M, a[1] + 0.12 * M), (a[0] + 0.25 * M, a[1] - 0.08 * M)], (96, 74, 52)
        )
    _bar(p, (sx, sy), top, 0.5 * M, (150, 116, 78))
    p.polygon(
        [
            (top[0] - 0.9 * M, top[1] + 0.3 * M),
            (top[0], top[1] - 0.9 * M),
            (top[0] + 0.9 * M, top[1] + 0.3 * M),
            (top[0], top[1] + 0.7 * M),
        ],
        (104, 94, 82),
        shade((104, 94, 82), 0.6),
    )
    for end in ((-4.0, 2.5), (5.5, -1.5)):
        _bar(p, g.at(1.0, 1.0, 8.4), g.at(end[0], end[1], 1.0), 0.18 * M, shade(PRESS_TIMBER, 1.1))


def _cotton_bales(p: Painter, f: Frame, spots: list[tuple[float, float, int]]) -> None:
    """Pressed bales of cotton wrapped in burlap and bound with iron ties, standing on end, two
    high at some of `spots` (u, v, stacked)."""
    for u, v, stacked in sorted(spots, key=lambda s: s[0] - s[1]):
        g = Frame(*f.at(u, v))
        for level in range(stacked):
            z = level * 1.35
            lit, side = _hall(p, g, (0, 0.9, 0, 0.55), z, z + 1.3, BURLAP, shade(BURLAP, 1.1))
            for face, width in ((lit, 0.9), (side, 0.55)):
                for t in (0.3, 0.65, 1.0):
                    _rod(p, face, (0, z + t), (width, z + t), 0.04, (84, 80, 76))
                _pane(p, face, 0.1, width - 0.1, z + 0.05, z + 0.12, COTTON, k=0.95)


def _cotton_scale(p: Painter, f: Frame, u: float, v: float) -> None:
    """The weighing tripod: three poles leant together over a beam scale hung from their top,
    a basket of picked cotton hooked under it."""
    x, y = f.at(u, v)
    pole = (128, 100, 70)
    apex = (x, y - 3.4 * M)
    for dx, dy in ((-1.0, 0.2), (0.9, 0.35), (0.1, -0.6)):
        _bar(p, (x + dx * M, y + dy * M), apex, 0.08 * M, pole)
    _bar(p, (apex[0], apex[1] + 0.2 * M), (apex[0], apex[1] + 0.9 * M), 0.03 * M, (70, 66, 60))
    _bar(
        p,
        (apex[0] - 0.7 * M, apex[1] + 0.95 * M),
        (apex[0] + 0.5 * M, apex[1] + 0.85 * M),
        0.06 * M,
        (70, 66, 60),
    )
    p.blob(
        apex[0] - 0.75 * M, apex[1] + 0.9 * M, apex[0] - 0.55 * M, apex[1] + 1.15 * M, (60, 58, 56)
    )
    bx, by = apex[0] + 0.45 * M, apex[1] + 2.0 * M
    _bar(p, (apex[0] + 0.45 * M, apex[1] + 0.9 * M), (bx, by - 0.7 * M), 0.03 * M, (70, 66, 60))
    _turned(p, bx, by, [(0, 0.3 * M), (0.5 * M, 0.4 * M)], (176, 140, 90))
    p.blob(bx - 0.4 * M, by - 0.8 * M, bx + 0.4 * M, by - 0.4 * M, COTTON)


def _cotton_wagon(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """A wagon with high board sides heaped over them with seed cotton fresh from the field."""
    g = Frame(*f.at(u, v))
    long, wide = 3.6, 1.7
    _cast(p, g, (0, long, 0, wide), 2.2, 0.2)
    lit, _ = _hall(p, g, (0, long, 0, wide), 0.8, 1.7, (126, 96, 66), COTTON)
    for z in (1.1, 1.4):
        _rod(p, lit, (0, z), (long, z), 0.03, (96, 72, 50))
    for _ in range(14):
        x, y = g.at(
            rng.uniform(0.3, long - 0.3), rng.uniform(0.2, wide - 0.2), 1.7 + rng.uniform(0.1, 0.7)
        )
        r = rng.uniform(0.3, 0.55) * M
        p.blob(x - r, y - r * 0.7, x + r, y + r * 0.6, shade(COTTON, rng.uniform(0.9, 1.0)))
    _wheel(p, lit, 0.8, 0.55, 0.55, 0.12, (118, 88, 60))
    _wheel(p, lit, 2.9, 0.65, 0.65, 0.12, (118, 88, 60))
    for dv in (0.3, wide - 0.3):
        _bar(p, g.at(-0.1, dv, 0.9), g.at(-2.0, dv, 0.05), 0.07 * M, (118, 88, 60))


def cotton_farm() -> Sprite:
    """A cotton farm round a yard open to its field: on one side the dogtrot house of grey
    weathered boards, two pens under one roof with an open passage between them, a porch
    along its front and a fieldstone chimney up its gable; on the other the two-storey gin
    house on brick piers with seed cotton spilling from its loft door; in the yard the tall
    timber screw press with its long sweeps, bales of cotton in burlap, a weighing tripod with
    a basket of cotton on its scale and a wagon heaped with seed cotton."""
    rng = random.Random(1859)
    p = Painter(64, 56, (32, 40))
    f = SITE
    _worn(
        p,
        [
            (-2.6, -8.0),
            (-1.4, -4.0),
            (-0.6, 0.6),
            (2.6, 2.0),
            (7.4, 2.0),
            (8.0, -0.6),
            (5.4, -3.6),
            (1.6, -6.6),
            (-0.6, -8.8),
        ],
        41,
    )
    _gin_house(p, f, -0.5, 3.0, rng)
    _dogtrot_house(p, f, -8.5, -12.0, rng)
    _cotton_bales(p, f, [(0.4, 1.3, 2), (1.4, 1.3, 1), (0.6, 0.4, 1)])
    _screw_press(p, f, 4.2, -2.8, rng)
    _cotton_wagon(p, f, -1.6, -7.2, rng)
    _cotton_scale(p, f, 7.6, -0.6)
    return p.sprite()


FINCA_WHITE: RGB = (246, 242, 232)
OCHRE_TRIM: RGB = (214, 150, 72)
FINCA_TILE: RGB = (196, 104, 64)
SHUTTER_GREEN: RGB = (64, 112, 84)
ORANGE: RGB = (244, 142, 36)
CRATE_WOOD: RGB = (196, 164, 112)
TANK_STONE: RGB = (202, 192, 170)
ACEQUIA: RGB = (92, 142, 170)


def _orange_crates(
    p: Painter, f: Frame, stacks: list[tuple[float, float, int]], rng: random.Random
) -> None:
    """Stacks of slatted crates of oranges, `count` high at each (u, v, count), back to front."""
    for u, v, count in sorted(stacks, key=lambda s: s[0] - s[1]):
        g = Frame(*f.at(u, v))
        for k in range(count):
            z = k * 0.36
            lit, side = _hall(
                p, g, (0, 0.65, 0, 0.42), z, z + 0.34, CRATE_WOOD, shade(ORANGE, 0.75)
            )
            for face, width in ((lit, 0.65), (side, 0.42)):
                _rod(
                    p,
                    face,
                    (0.02, z + 0.17),
                    (width - 0.02, z + 0.17),
                    0.05,
                    shade(CRATE_WOOD, 0.6),
                )
            if k == count - 1:
                for du, dv in ((0.15, 0.12), (0.45, 0.1), (0.3, 0.3), (0.5, 0.32), (0.12, 0.3)):
                    x, y = g.at(du, dv, z + 0.4)
                    r = 0.11 * M
                    p.blob(x - r, y - r, x + r, y + r, shade(ORANGE, rng.uniform(0.9, 1.1)))


def _finca_house(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """The finca 12 by 7 m: two storeys of whitewash, an arcade of three round arches along its
    ground floor turned to the yard, its upper windows framed in ochre with green shutters, a
    roof of terracotta pantiles and a little bell gable on its ridge."""
    long, deep, high, rise = 12.0, 7.0, 6.2, 2.4
    g = Frame(*f.at(u, v))
    _cast(p, g, (0, long, 0, deep), high + rise * 0.6)
    lit, side = _hall(p, g, (0, long, 0, deep), 0, high, FINCA_WHITE)
    for face, width in ((lit, long), (side, deep)):
        _pane(p, face, 0, width, 0, 0.45, OCHRE_TRIM)
        _ledge(p, face, -0.05, width + 0.05, high, 0.15, 0.22, OCHRE_TRIM)
        for _ in range(int(width * 1.4)):
            s0, z0 = rng.uniform(0.2, width - 0.5), rng.uniform(0.6, high - 0.4)
            _pane(p, face, s0, s0 + rng.uniform(0.3, 0.6), z0, z0 + 0.06, FINCA_WHITE, k=0.93)
    _arcade(p, lit, [(0.8, 3.0), (3.6, 5.8), (6.4, 8.6)], 2.4, (66, 52, 44))
    for s0, s1 in ((0.8, 3.0), (3.6, 5.8), (6.4, 8.6)):
        _ledge(p, lit, s0 - 0.15, s0 + 0.05, 2.45, 0.08, 0.1, OCHRE_TRIM)
        _ledge(p, lit, s1 - 0.05, s1 + 0.15, 2.45, 0.08, 0.1, OCHRE_TRIM)
    _door(p, lit, 10.3, 1.2, 0.0, 2.4, FINCA_WHITE, (110, 74, 48), OCHRE_TRIM, planks=True)
    for s in (1.9, 4.7, 7.5, 10.3):
        _pane(p, lit, s - 0.62, s + 0.62, 3.5, 5.3, OCHRE_TRIM)
        _casement(
            p, lit, s, 3.65, 5.15, 0.9, OCHRE_TRIM, WHITE, bars="cross", shutters=SHUTTER_GREEN
        )
    for s in (1.8, 5.2):
        _pane(p, side, s - 0.62, s + 0.62, 3.5, 5.3, OCHRE_TRIM)
        _casement(
            p, side, s, 3.65, 5.15, 0.9, OCHRE_TRIM, WHITE, bars="cross", shutters=SHUTTER_GREEN
        )
    _gable_roof(
        p,
        g,
        long,
        deep,
        high,
        rise,
        FINCA_TILE,
        "pantile",
        FINCA_WHITE,
        rng,
        eave=0.45,
        verge=0.25,
        board=OCHRE_TRIM,
    )
    _shadow(p, lit, 0, long, high - 0.5, high, 0.24)
    bell = Face(g, 2.4, deep / 2, True)
    zt = high + rise
    _hall(
        p,
        g,
        (1.8, 3.0, deep / 2 - 0.2, deep / 2 + 0.2),
        zt - 0.4,
        zt + 1.6,
        FINCA_WHITE,
        FINCA_WHITE,
    )
    a = bell.at
    p.polygon([a(-0.6, zt + 1.6), a(0.6, zt + 1.6), a(0, zt + 2.3)], bell.tone(FINCA_WHITE))
    _pane(p, bell, -0.3, 0.3, zt + 0.5, zt + 1.3, (66, 52, 44))
    x, y = bell.at(0, zt + 1.05, 0.05)
    p.blob(x - 0.22 * M, y - 0.3 * M, x + 0.22 * M, y + 0.2 * M, (176, 136, 60))


def _packing_arcade(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """The packing house 5.5 by 10 m, whitewashed, open to the yard along its side through four
    round arches on square piers onto crates of oranges and the sorting table, under a roof of
    terracotta pantiles running back from its gable."""
    long, deep, high, rise = 5.5, 10.0, 4.0, 2.0
    g = Frame(*f.at(u, v))
    _cast(p, g, (0, long, 0, deep), high + rise * 0.6)
    back = Face(g, 0, 0, False)
    _pane(p, back, 0, deep, 0, high, shade(FINCA_WHITE, 0.82))
    _shadow(p, back, 0, deep, 0, high, 0.35)
    _hall(p, g, (1.2, 2.4, 1.0, deep - 1.0), 0, 0.9, CRATE_WOOD, shade(ORANGE, 0.8))
    for k in range(int((deep - 2.2) / 0.35)):
        x, y = g.at(1.5 + 0.5 * (k % 2), 1.2 + 0.35 * k, 1.0)
        p.blob(x - 0.12 * M, y - 0.12 * M, x + 0.12 * M, y + 0.12 * M, ORANGE)
    _orange_crates(p, g, [(0.3, 1.0, 3), (0.3, 1.7, 3), (0.3, 7.8, 2), (0.3, 8.5, 3)], rng)
    gable, _ = _hall(p, g, (0, long, 0, 0.3), 0, high, FINCA_WHITE)
    _pane(p, gable, 0, long, 0, 0.45, OCHRE_TRIM)
    _hall(p, g, (long - 0.5, long, deep - 0.3, deep), 0, high, FINCA_WHITE)
    piers = [0.0, 2.4, 4.8, 7.2, deep - 0.5]
    front = Face(g, long, 0, False)
    for s in piers:
        _hall(p, g, (long - 0.5, long, s, s + 0.5), 0, high, FINCA_WHITE, FINCA_WHITE)
    for s0, s1 in zip([x + 0.5 for x in piers[:-1]], piers[1:], strict=True):
        mid, half = (s0 + s1) / 2, (s1 - s0) / 2
        _pane(p, front, s0, s1, 2.5, high, FINCA_WHITE)
        arc_under = [
            front.at(mid + half * math.cos(t), 2.5 + half * 0.75 * math.sin(t))
            for t in [math.pi * k / 10 for k in range(11)]
        ]
        p.polygon([front.at(s0, 2.5), *arc_under[::-1], front.at(s1, 2.5)], (66, 52, 44))
    _pane(p, front, 0, deep, high - 0.3, high, OCHRE_TRIM)

    def oculus(wall: Wall) -> None:
        _disc(p, wall.face, long / 2, high + 0.8, 0.35, OCHRE_TRIM)
        _disc(p, wall.face, long / 2, high + 0.8, 0.25, (66, 52, 44))

    _end_on_roof(
        p,
        g,
        long,
        deep,
        high,
        rise,
        shade(FINCA_TILE, 0.95),
        "pantile",
        FINCA_WHITE,
        rng,
        eave=0.4,
        verge=0.25,
        dress_gable=oculus,
        board=OCHRE_TRIM,
    )


def _alberca(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """The alberca, a square tank of whitewashed stone a metre high holding the water for the
    grove, its channel running off along the ground to the trees with a little sluice in it."""
    g = Frame(*f.at(u, v))
    size, high = 3.2, 1.0
    _cast(p, g, (0, size, 0, size), high, 0.4)
    lit, side = _hall(p, g, (0, size, 0, size), 0, high, TANK_STONE, TANK_STONE)
    a = g.at
    p.polygon(
        [
            a(0.25, 0.25, high),
            a(size - 0.25, 0.25, high),
            a(size - 0.25, size - 0.25, high),
            a(0.25, size - 0.25, high),
        ],
        ACEQUIA,
    )
    p.polygon(
        [
            a(0.25, size - 0.25, high),
            a(size - 0.25, size - 0.25, high),
            a(size - 0.25, size - 0.6, high),
            a(0.25, size - 0.6, high),
        ],
        shade(ACEQUIA, 0.7),
    )
    _bar(p, a(0.6, 0.8, high), a(2.4, 1.4, high), 0.05 * M, shade(ACEQUIA, 1.4))
    for face, width in ((lit, size), (side, size)):
        for _ in range(4):
            s0 = rng.uniform(0.2, width - 0.6)
            _pane(p, face, s0, s0 + 0.4, 0.2, 0.45, TANK_STONE, k=0.88)
    run = [a(size - 0.2, 1.2), a(size + 4.0, 1.2), a(size + 4.0, 1.9), a(size - 0.2, 1.9)]
    p.polygon(run, shade(TANK_STONE, 0.85), shade(TANK_STONE, 0.6))
    p.polygon(
        [a(size - 0.2, 1.35), a(size + 4.0, 1.35), a(size + 4.0, 1.75), a(size - 0.2, 1.75)],
        ACEQUIA,
    )
    _hall(p, g, (size + 1.6, size + 1.75, 1.15, 1.95), 0, 0.6, (110, 82, 58), (110, 82, 58))


def _crate_cart(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """A two-wheeled cart painted blue loaded with crates of oranges, its shafts down."""
    g = Frame(*f.at(u, v))
    long, wide = 2.6, 1.5
    blue = (70, 104, 150)
    _cast(p, g, (0, long, 0, wide), 1.8, 0.2)
    lit, _ = _hall(p, g, (0, long, 0, wide), 0.7, 0.9, blue, shade(CRATE_WOOD, 0.9))
    _orange_crates(
        p,
        Frame(*g.at(0.1, 0.1, 0.9)),
        [(0.0, 0.0, 2), (0.7, 0.0, 2), (1.4, 0.0, 1), (0.0, 0.5, 1), (0.7, 0.5, 2)],
        rng,
    )
    _wheel(p, lit, long / 2, 0.62, 0.62, 0.12, (196, 160, 70))
    for dv in (0.25, wide - 0.25):
        _bar(p, g.at(-0.1, dv, 0.8), g.at(-1.9, dv, 0.05), 0.07 * M, blue)


def orange_finca() -> Sprite:
    """An orange finca round a yard open to its grove: on one side the finca, two storeys of
    whitewash with an arcade along its ground floor, ochre-framed windows with green shutters
    and a bell gable on its roof of terracotta pantiles; on the other the packing house open to
    the yard through round arches onto crates of oranges; in the yard the alberca tank of water
    with its channel running off to the trees, crates of oranges stacked and a blue cart loaded
    with them."""
    rng = random.Random(1872)
    p = Painter(64, 54, (32, 38))
    f = SITE
    _worn(
        p,
        [
            (-2.6, -8.0),
            (-1.4, -4.0),
            (-0.6, 0.8),
            (2.6, 2.0),
            (7.4, 2.0),
            (8.0, -0.6),
            (5.4, -3.6),
            (1.6, -6.6),
            (-0.6, -8.8),
        ],
        43,
    )
    _finca_house(p, f, -1.0, 3.0, rng)
    _packing_arcade(p, f, -8.5, -11.0, rng)
    _alberca(p, f, 3.0, -3.6, rng)
    _orange_crates(
        p, f, [(-2.4, -3.0, 3), (-2.4, -2.3, 2), (-1.7, -2.6, 3), (0.2, 1.6, 2), (0.9, 1.6, 3)], rng
    )
    _crate_cart(p, f, -1.4, -7.6, rng)
    return p.sprite()


CORAL_STONE: RGB = (196, 182, 156)
MILL_CAP: RGB = (110, 92, 74)
SAIL_CLOTH: RGB = (232, 224, 204)
COPPER_PAN: RGB = (184, 108, 62)
SYRUP: RGB = (120, 70, 36)
CANE: RGB = (176, 186, 110)
BAGASSE: RGB = (214, 200, 150)
HOGSHEAD: RGB = (140, 98, 62)
STEAM: RGB = (236, 236, 236)


def _sugar_mill(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """The sugar windmill: a round tower of coral stone 6 m across and 9 m high, tapering a
    little, with a door and small windows, under a wooden cap turned into the wind with four
    lattice sails, two of them spread with canvas."""
    x, y = f.at(u, v)
    r0, r1, tall = 3.1 * M, 2.5 * M, 9.0 * M
    _oval_glaze(p, x - r0 * 1.05, y - r0 * 0.45, x + r0 * 1.9, y + r0 * 0.75, CAST, 0.25)
    _turned(p, x, y, [(0, r0), (tall * 0.5, (r0 + r1) / 2 + 0.05 * M), (tall, r1)], CORAL_STONE)
    for _ in range(70):
        t = rng.uniform(0.1, math.pi - 0.1)
        h = rng.uniform(0.2, 0.97) * tall
        rr = r0 + (r1 - r0) * h / tall
        sx, sy = x + rr * 0.97 * math.cos(t), y - h + rr * 0.48 * math.sin(t)
        tone = rng.uniform(0.86, 1.1) * (1.0 if math.cos(t) < 0.3 else 0.8)
        p.blob(sx - 0.22 * M, sy - 0.1 * M, sx + 0.22 * M, sy + 0.1 * M, shade(CORAL_STONE, tone))
    p.rect(x - 1.4 * M, y - 2.4 * M, x - 0.5 * M, y + 0.4 * M, (62, 50, 42))
    for h, t in ((4.0, 2.3), (6.6, 1.7), (5.2, 0.9)):
        rr = r0 + (r1 - r0) * h * M / tall
        sx, sy = x + rr * math.cos(t), y - h * M + rr * 0.5 * math.sin(t)
        p.rect(sx - 0.25 * M, sy - 0.5 * M, sx + 0.25 * M, sy + 0.1 * M, (62, 50, 42))
    top = y - tall
    _turned(
        p,
        x,
        top,
        [(0, r1 * 1.08), (0.9 * M, r1 * 0.95), (1.8 * M, r1 * 0.55), (2.2 * M, 0.2 * M)],
        MILL_CAP,
    )
    hub = (x - 1.6 * M, top - 0.9 * M)
    for k, angle in enumerate((0.75, 2.35, 3.9, 5.5)):
        dx, dy = math.cos(angle), -math.sin(angle) * 0.85
        tip = (hub[0] + dx * 6.4 * M, hub[1] + dy * 6.4 * M)
        wide = (1.5 if k % 2 == 0 else 0.5) * M
        nx, ny = -dy * wide, dx * wide
        base = (hub[0] + dx * 1.2 * M, hub[1] + dy * 1.2 * M)
        quad = [base, tip, (tip[0] + nx, tip[1] + ny), (base[0] + nx, base[1] + ny)]
        p.polygon(
            quad, SAIL_CLOTH if k % 2 == 0 else shade(SAIL_CLOTH, 0.82), shade(SAIL_CLOTH, 0.55)
        )
        for j in range(1, 5):
            t = 0.19 + 0.81 * j / 5
            a = (hub[0] + dx * 6.4 * M * t, hub[1] + dy * 6.4 * M * t)
            p.line([a, (a[0] + nx, a[1] + ny)], (110, 92, 72))
        _bar(p, hub, tip, 0.16 * M, (92, 74, 56))
    tail_x, tail_y = x + 1.4 * M, top - 0.6 * M
    _bar(p, (tail_x, tail_y), (x + 3.2 * M, y - 1.0 * M), 0.12 * M, (92, 74, 56))


def _boiling_house(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """The boiling house 6 by 12 m of rough stone under a roof of shingles, open along its side
    to the yard between stone piers on the train of copper pans set in their masonry bench,
    steaming with the boiling cane juice, and its tall square chimney of stone at its far end
    trailing smoke."""
    long, deep, high, rise = 6.0, 12.0, 3.8, 2.4
    g = Frame(*f.at(u, v))
    _cast(p, g, (0, long, 0, deep), high + rise * 0.6)
    _hall(
        p,
        g,
        (long / 2 - 0.7, long / 2 + 0.7, deep - 0.4, deep + 1.0),
        0,
        13.0,
        CORAL_STONE,
        shade(CORAL_STONE, 0.7),
    )
    chimney = Face(g, long / 2 - 0.7, deep - 0.4, True)
    for z in [0.6 + 0.9 * k for k in range(14)]:
        _rod(p, chimney, (0, z), (1.4, z), 0.04, shade(CORAL_STONE, 0.75))
    for k in range(6):
        t = k / 5
        cx, cy = g.at(long / 2, deep + 0.3, 13.4 + 2.5 * t)
        cx += 1.6 * M * t**1.3
        rr = (0.4 + 0.5 * t) * M
        p.glaze(
            [
                (cx + rr * math.cos(a), cy + rr * 0.7 * math.sin(a))
                for a in [2 * math.pi * i / 10 for i in range(10)]
            ],
            (190, 190, 194),
            0.5 * (1 - t) + 0.1,
        )
    back = Face(g, 0, 0, False)
    _pane(p, back, 0, deep, 0, high, CORAL_STONE)
    _rubble(p, Wall(back, deep, high), 0, high, rng)
    _shadow(p, back, 0, deep, 0, high, 0.4)
    _hall(
        p, g, (0.8, 2.8, 0.8, deep - 0.8), 0, 1.1, shade(CORAL_STONE, 0.9), shade(CORAL_STONE, 1.05)
    )
    for k in range(5):
        cv = 1.9 + 2.0 * k
        x, y = g.at(1.8, cv, 1.1)
        r = (0.75 - 0.06 * k) * M
        p.ellipse(x - r, y - r * 0.5, x + r, y + r * 0.5, COPPER_PAN)
        p.ellipse(
            x - r * 0.78, y - r * 0.38, x + r * 0.78, y + r * 0.38, shade(SYRUP, 1.0 + 0.1 * k)
        )
        for j in range(3):
            sx = x + (j - 1) * 0.3 * M
            p.glaze(
                [
                    (sx + 0.25 * M * math.cos(a), y - (0.9 + 0.5 * j) * M + 0.2 * M * math.sin(a))
                    for a in [2 * math.pi * i / 8 for i in range(8)]
                ],
                STEAM,
                0.35,
            )
    gable, _ = _hall(p, g, (0, long, 0, 0.4), 0, high, CORAL_STONE)
    _rubble(p, Wall(gable, long, high), 0, high, rng)
    _pane(p, gable, long / 2 - 0.5, long / 2 + 0.5, 1.0, 2.2, (62, 50, 42))
    for s in (0.0, 3.6, 7.2, deep - 0.6):
        _hall(p, g, (long - 0.6, long, s, s + 0.6), 0, high, CORAL_STONE, CORAL_STONE)
    front = Face(g, long, 0, False)
    _rod(p, front, (0, high - 0.25), (deep, high - 0.25), 0.4, (110, 86, 62))

    def louvres(wall: Wall) -> None:
        _rubble(p, wall, high, wall.apex or high, rng)
        _pane(p, wall.face, long / 2 - 0.5, long / 2 + 0.5, high + 0.4, high + 1.3, (62, 50, 42))

    _end_on_roof(
        p,
        g,
        long,
        deep,
        high,
        rise,
        (122, 98, 76),
        "plain",
        CORAL_STONE,
        rng,
        eave=0.4,
        verge=0.25,
        dress_gable=louvres,
    )


def _hogsheads(p: Painter, f: Frame, spots: list[tuple[float, float]]) -> None:
    """Hogsheads of brown sugar standing on end, bound with hoops, packed for the ships."""
    for u, v in sorted(spots, key=lambda s: s[0] - s[1]):
        x, y = f.at(u, v)
        r = 0.5 * M
        _turned(
            p,
            x,
            y,
            [(0, r * 0.88), (0.6 * M, r), (1.2 * M, r * 0.88)],
            HOGSHEAD,
            shade(HOGSHEAD, 1.2),
        )
        for h in (0.15, 0.55, 1.0):
            pts = [
                (x + r * 0.97 * math.cos(t), y - h * M + r * 0.48 * math.sin(t))
                for t in [math.pi * i / 8 for i in range(9)]
            ]
            p.line(pts, (64, 58, 54))


def _cane_cart(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """A two-wheeled cart piled with bundles of cut sugar cane, the stalks sticking out over its
    tail, its shafts on the ground."""
    g = Frame(*f.at(u, v))
    long, wide = 3.0, 1.6
    _cast(p, g, (0, long, 0, wide), 1.8, 0.2)
    lit, _ = _hall(p, g, (0, long, 0, wide), 0.75, 0.95, (128, 96, 66), shade(CANE, 0.8))
    for k in range(18):
        sv = 0.15 + (wide - 0.3) * (k % 6) / 5
        sz = 1.0 + 0.18 * (k // 6)
        _bar(
            p,
            g.at(-0.4, sv, sz + 0.05),
            g.at(long + 1.0, sv, sz),
            0.12 * M,
            shade(CANE, rng.uniform(0.82, 1.12)),
        )
    for k in range(4):
        x, y = g.at(long + 1.0, 0.3 + 0.3 * k, 1.3)
        p.line([(x, y), (x + 0.4 * M, y - 0.6 * M)], (110, 150, 70))
    _wheel(p, lit, long / 2, 0.62, 0.62, 0.12, (118, 88, 60))
    for dv in (0.3, wide - 0.3):
        _bar(p, g.at(-0.1, dv, 0.85), g.at(-1.9, dv, 0.05), 0.07 * M, (118, 88, 60))


def sugar_estate() -> Sprite:
    """A sugar estate round a yard open to its cane: on one side the boiling house of rough
    stone open to the yard on its train of steaming copper pans, its tall square chimney
    trailing smoke; on the other the round stone windmill that crushes the cane, its cap turned
    into the wind and two of its four sails spread with canvas; in the yard a cart piled with
    cut cane, a heap of crushed cane drying for the fires and hogsheads of brown sugar."""
    rng = random.Random(1834)
    p = Painter(66, 66, (32, 48))
    f = SITE
    _worn(
        p,
        [
            (-2.6, -8.0),
            (-1.4, -4.0),
            (-0.6, 0.8),
            (2.6, 2.0),
            (7.4, 2.0),
            (8.0, -0.6),
            (5.4, -3.6),
            (1.6, -6.6),
            (-0.6, -8.8),
        ],
        47,
    )
    _sugar_mill(p, f, 5.0, 7.0, rng)
    _boiling_house(p, f, -9.0, -11.0, rng)
    x, y = f.at(5.4, -1.4)
    p.blob(x - 1.8 * M, y - 0.9 * M, x + 1.8 * M, y + 0.5 * M, shade(BAGASSE, 0.85))
    p.blob(x - 1.4 * M, y - 1.2 * M, x + 1.0 * M, y - 0.2 * M, BAGASSE)
    for _ in range(12):
        bx, by = x + rng.uniform(-1.6, 1.6) * M, y + rng.uniform(-0.9, 0.3) * M
        p.line([(bx, by), (bx + 0.3 * M, by - 0.1 * M)], shade(BAGASSE, 0.7))
    _hogsheads(p, f, [(0.4, 1.2), (1.4, 1.2), (0.9, 0.4), (2.4, 1.0)])
    _cane_cart(p, f, -1.0, -6.8, rng)
    return p.sprite()


BANANA_YELLOW: RGB = (232, 206, 116)
RED_TIN: RGB = (168, 70, 54)
GREEN_STEM: RGB = (104, 150, 60)
BANANA_LEAF: RGB = (78, 140, 62)
RAIL: RGB = (70, 66, 62)
SLEEPER: RGB = (104, 84, 64)


def _stilt_house(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """The foreman's house 6 by 10 m raised 1.6 m on posts against the wet, its boards painted
    banana yellow with white trim, a veranda along its front turned to the yard with a white
    railing and steps down, and a roof of red-painted tin."""
    long, deep, high, rise, lift = 6.0, 10.0, 3.0, 2.0, 1.6
    g = Frame(*f.at(u, v))
    _cast(p, g, (0, long, 0, deep), lift + high + rise * 0.6)
    for su in (0.3, long - 0.3):
        for sv in (0.3, deep / 2, deep - 0.3):
            _hall(
                p,
                g,
                (su - 0.15, su + 0.15, sv - 0.15, sv + 0.15),
                0,
                lift,
                (96, 76, 58),
                (96, 76, 58),
            )
    out = 2.0
    for sv in (0.3, deep / 3, 2 * deep / 3, deep - 0.3):
        _hall(
            p,
            g,
            (long + out - 0.3, long + out - 0.1, sv - 0.1, sv + 0.1),
            0,
            lift,
            (96, 76, 58),
            (96, 76, 58),
        )
    gable, front = _hall(p, g, (0, long, 0, deep), lift, lift + high, BANANA_YELLOW)
    for face, width in ((gable, long), (front, deep)):
        _boarding(p, Wall(face, width, lift + high), lift, lift + high, BANANA_YELLOW, rng)
        for s0, s1 in ((0, 0.15), (width - 0.15, width)):
            _pane(p, face, s0, s1, lift, lift + high, WHITE, k=0.95)
    for s in (1.6, 3.6, 6.6, 8.4):
        _casement(
            p,
            front,
            s,
            lift + 0.8,
            lift + 2.3,
            0.9,
            BANANA_YELLOW,
            WHITE,
            bars="cross",
            shutters=shade(GREEN_STEM, 0.8),
        )
    _door(p, front, 5.1, 1.0, lift, 2.2, BANANA_YELLOW, (110, 80, 56), WHITE)
    _casement(
        p,
        gable,
        long / 2,
        lift + 0.8,
        lift + 2.3,
        0.9,
        BANANA_YELLOW,
        WHITE,
        bars="cross",
        shutters=shade(GREEN_STEM, 0.8),
    )
    _hall(p, g, (long, long + out, 0, deep), lift - 0.15, lift, (140, 112, 80), (172, 142, 102))
    rail = Face(g, long + out - 0.15, 0, False)
    for sv in [0.2 + 0.3 * k for k in range(int(deep / 0.3))]:
        if abs(sv - 5.1) > 0.8:
            _rod(p, rail, (sv, lift), (sv, lift + 0.8), 0.04, WHITE)
    _rod(p, rail, (0, lift + 0.8), (deep, lift + 0.8), 0.08, WHITE)
    for sv in (0.15, deep / 3, 2 * deep / 3, deep - 0.15):
        _rod(p, rail, (sv, lift), (sv, lift + high - 0.3), 0.12, WHITE)
    for k in range(6):
        z = lift * (k + 1) / 6
        _hall(
            p,
            g,
            (long + out + 0.3 * (5 - k), long + out + 0.3 * (6 - k), 4.4, 5.8),
            0,
            z,
            (140, 112, 80),
            (172, 142, 102),
        )
    lean = Slope(
        (long + out + 0.3, -0.3, lift + high - 0.5),
        (0, 1),
        (-1, 0),
        0.2,
        deep + 0.6,
        ((0.0, out + 0.3), (deep + 0.6, out + 0.3)),
    )
    _roof_plane(p, g, lean, shade(RED_TIN, SHADED * 1.05), "seam", rng)
    _end_on_roof(
        p,
        g,
        long,
        deep,
        lift + high,
        rise,
        RED_TIN,
        "seam",
        BANANA_YELLOW,
        rng,
        eave=0.4,
        verge=0.3,
        board=WHITE,
    )


def _banana_stem(p: Painter, x: float, y: float, hang: bool, rng: random.Random) -> None:
    """A stem of green bananas 1.2 m long, its hands of fruit clustered round its stalk, hung
    from a hook or laid on its side."""
    if hang:
        _bar(p, (x, y - 1.5 * M), (x, y + 0.05 * M), 0.06 * M, (120, 100, 70))
        for k in range(6):
            hy = y - 1.2 * M + 0.2 * M * k
            w = (0.32 - 0.02 * abs(k - 2)) * M
            p.blob(
                x - w, hy - 0.12 * M, x + w, hy + 0.12 * M, shade(GREEN_STEM, 0.9 + 0.05 * (k % 2))
            )
            p.blob(x - w * 0.8, hy - 0.12 * M, x - w * 0.1, hy, shade(GREEN_STEM, 1.2))
    else:
        for k in range(6):
            hx = x - 0.5 * M + 0.2 * M * k
            p.blob(
                hx - 0.14 * M,
                y - 0.5 * M,
                hx + 0.14 * M,
                y,
                shade(GREEN_STEM, 0.9 + 0.08 * (k % 2)),
            )
            p.blob(hx - 0.12 * M, y - 0.5 * M, hx, y - 0.3 * M, shade(GREEN_STEM, 1.2))


def _packing_shed(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """The packing shed 10 by 5.5 m under a roof of red-painted tin on tall posts, its floor a
    loading deck at the height of a wagon bed, hung along its front with stems of green bananas
    and stacked with them, a narrow-gauge track running along it out to the front."""
    long, deep, high, rise, deck = 10.0, 5.5, 4.4, 1.6, 1.1
    g = Frame(*f.at(u, v))
    _cast(p, g, (0, long, 0, deep), high + rise * 0.6)
    _hall(p, g, (0.2, long - 0.2, 0.2, deep - 0.2), 0, deck, (120, 96, 70), (156, 126, 90))
    floor = Face(g, 0.2, 0.2, True)
    for s in [0.5 + 0.6 * k for k in range(16)]:
        _rod(p, floor, (s, 0), (s, deck), 0.05, (96, 76, 56))
    for k in range(9):
        x, y = g.at(1.0 + 0.9 * k, 2.8, deck)
        _banana_stem(p, x, y, False, rng)
    for su in (0.1, long / 2, long - 0.1):
        for sv in (0.1, deep - 0.1):
            x, y = g.at(su, sv)
            _bar(p, (x, y), g.at(su, sv, high), 0.18 * M, (110, 86, 62))
    _bar(p, g.at(0.1, 0.4, high - 0.5), g.at(long - 0.1, 0.4, high - 0.5), 0.1 * M, (110, 86, 62))
    for k in range(11):
        x, y = g.at(0.6 + 0.85 * k, 0.4, 1.9)
        _banana_stem(p, x, y, True, rng)
    _gable_roof(
        p,
        g,
        long,
        deep,
        high,
        rise,
        RED_TIN,
        "seam",
        (122, 98, 72),
        rng,
        eave=0.5,
        verge=0.4,
    )
    sv0 = -1.6
    a = g.at
    for k in range(14):
        su = -0.5 + 0.9 * k
        _bar(p, a(su, sv0 - 0.65), a(su, sv0 + 0.65), 0.18 * M, SLEEPER)
    for dv in (-0.45, 0.45):
        _bar(p, a(-0.8, sv0 + dv, 0.08), a(12.0, sv0 + dv, 0.08), 0.06 * M, RAIL)
    wagon = Frame(*a(6.6, sv0 - 0.7))
    lit, _ = _hall(p, wagon, (0, 2.6, 0, 1.4), 0.45, 0.7, (88, 80, 72), (122, 104, 80))
    for s in (0.5, 2.1):
        _disc(p, lit, s, 0.3, 0.28, (54, 52, 50), 0.02)
    for k in range(5):
        x, y = wagon.at(0.3 + 0.45 * k, 0.7, 0.7)
        _banana_stem(p, x, y, False, rng)


def banana_farm() -> Sprite:
    """A banana farm round a yard open to its plants: on one side the foreman's house raised
    on posts, its boards banana yellow with a veranda along its front under red-painted tin; on
    the other the packing shed, its loading deck hung and stacked with stems of green bananas,
    and a narrow-gauge track along it with a little flat wagon loaded with stems."""
    rng = random.Random(1899)
    p = Painter(64, 56, (32, 40))
    f = SITE
    _worn(
        p,
        [
            (-2.6, -8.0),
            (-1.4, -4.0),
            (-0.6, 0.0),
            (2.6, 0.4),
            (7.4, 0.4),
            (8.0, -1.2),
            (5.4, -3.6),
            (1.6, -6.6),
            (-0.6, -8.8),
        ],
        53,
    )
    _packing_shed(p, f, -0.5, 3.4, rng)
    _stilt_house(p, f, -9.5, -11.0, rng)
    for su, sv in ((1.6, -5.2), (2.4, -5.0), (3.2, -5.4), (2.0, -6.0)):
        x, y = f.at(su, sv)
        p.polygon(
            [(x - 0.9 * M, y), (x, y - 0.3 * M), (x + 1.0 * M, y + 0.1 * M), (x, y + 0.4 * M)],
            BANANA_LEAF,
            shade(BANANA_LEAF, 0.7),
        )
        _banana_stem(p, x, y, False, rng)
    return p.sprite()


ADOBE: RGB = (200, 152, 108)
ADOBE_LIGHT: RGB = (220, 178, 132)
DOOR_BLUE: RGB = (58, 104, 150)
DATES: RGB = (120, 62, 36)
MAT: RGB = (186, 160, 104)
CAMEL: RGB = (198, 162, 112)
BLANKET: RGB = (168, 52, 48)
PALM_BEAM: RGB = (110, 84, 60)


def _parapet(p: Painter, g: Frame, ground: tuple[float, float, float, float], z: float) -> None:
    """A parapet of mud brick 0.6 m high round the flat roof on `ground` (u0, u1, v0, v1) at `z`,
    stepped up into little merlons at its corners."""
    u0, u1, v0, v1 = ground
    t = 0.3
    for part in (
        (u0, u1, v1 - t, v1),
        (u0, u0 + t, v0, v1),
        (u0, u1, v0, v0 + t),
        (u1 - t, u1, v0, v1),
    ):
        _hall(p, g, part, z, z + 0.6, ADOBE, ADOBE_LIGHT)
    for cu, cv in ((u0, v0), (u1 - 0.6, v0), (u1 - 0.6, v1 - 0.6)):
        _hall(p, g, (cu, cu + 0.6, cv, cv + 0.6), z + 0.6, z + 1.1, ADOBE, ADOBE_LIGHT)


def _date_mats(
    p: Painter, g: Frame, spots: list[tuple[float, float]], z: float, rng: random.Random
) -> None:
    """Mats of woven palm leaf laid out with dates spread on them to dry in the sun."""
    a = g.at
    for u, v in spots:
        p.polygon(
            [a(u, v, z), a(u + 1.6, v, z), a(u + 1.6, v + 1.1, z), a(u, v + 1.1, z)],
            MAT,
            shade(MAT, 0.7),
        )
        for _ in range(14):
            x, y = a(u + rng.uniform(0.15, 1.45), v + rng.uniform(0.15, 0.95), z + 0.02)
            r = 0.07 * M
            p.blob(x - r, y - r * 0.6, x + r, y + r * 0.6, shade(DATES, rng.uniform(0.8, 1.25)))


def _adobe_house(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """The date grower's house 6 by 9 m of mud brick smoothed with mud plaster, its flat roof
    behind a parapet with merlons at its corners and the ends of its palm-trunk beams sticking
    out under it, small grilled windows, a blue door turned to the yard and dates drying on
    mats on its roof."""
    long, deep, high = 6.0, 9.0, 4.2
    g = Frame(*f.at(u, v))
    _cast(p, g, (0, long, 0, deep), high + 0.8)
    gable, front = _hall(p, g, (0, long, 0, deep), 0, high, ADOBE, ADOBE_LIGHT)
    for face, width in ((gable, long), (front, deep)):
        for _ in range(int(width * 3)):
            s0, z0 = rng.uniform(0.1, width - 0.5), rng.uniform(0.1, high - 0.3)
            _pane(
                p,
                face,
                s0,
                s0 + rng.uniform(0.2, 0.6),
                z0,
                z0 + rng.uniform(0.1, 0.4),
                ADOBE,
                k=rng.choice((0.9, 0.95, 1.06)),
            )
        _pane(p, face, 0, width, 0, 0.35, ADOBE, k=0.82)
        s = 0.6
        while s < width - 0.3:
            _bar(
                p,
                face.at(s, high - 0.35, 0),
                face.at(s, high - 0.35, 0.5),
                0.16 * M,
                face.tone(PALM_BEAM),
            )
            s += 0.9
    for s in (1.4, 7.4):
        _pane(p, front, s - 0.35, s + 0.35, 2.4, 3.2, (60, 44, 36))
        for k in range(3):
            _rod(
                p,
                front,
                (s - 0.35 + 0.23 * (k + 0.5), 2.4),
                (s - 0.35 + 0.23 * (k + 0.5), 3.2),
                0.04,
                PALM_BEAM,
                0.02,
            )
    _pane(p, front, 3.8, 5.2, 0, 2.6, shade(ADOBE, 0.7))
    _door(p, front, 4.5, 1.1, 0.0, 2.3, ADOBE, DOOR_BLUE, shade(ADOBE_LIGHT, 1.05), planks=True)
    _pane(p, gable, long / 2 - 0.3, long / 2 + 0.3, 2.4, 3.1, (60, 44, 36))
    _date_mats(p, g, [(0.6, 1.0), (0.6, 2.6), (2.6, 5.4), (0.8, 6.8)], high, rng)
    _parapet(p, g, (0, long, 0, deep), high)


def _date_store(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """The date store, a tower of mud brick 4.5 m square and 8 m high with slits for air, its
    top crowned with merlons, and beside it a lower storeroom with a plank door to the yard."""
    g = Frame(*f.at(u, v))
    _cast(p, g, (0, 9.0, 0, 4.5), 8.0)
    low_lit, _ = _hall(p, g, (0, 4.5, 0.4, 4.5), 0, 3.4, ADOBE, ADOBE_LIGHT)
    _door(
        p, low_lit, 2.2, 1.2, 0.0, 2.2, ADOBE, (110, 84, 60), shade(ADOBE_LIGHT, 1.05), planks=True
    )
    _parapet(p, g, (0, 4.5, 0.4, 4.5), 3.4)
    lit, side = _hall(p, g, (4.5, 9.0, 0, 4.5), 0, 8.0, ADOBE, ADOBE_LIGHT)
    for face, width in ((lit, 4.5), (side, 4.5)):
        for _ in range(int(width * 6)):
            s0, z0 = rng.uniform(0.1, width - 0.4), rng.uniform(0.1, 7.6)
            _pane(
                p,
                face,
                s0,
                s0 + rng.uniform(0.2, 0.5),
                z0,
                z0 + rng.uniform(0.1, 0.4),
                ADOBE,
                k=rng.choice((0.9, 0.95, 1.06)),
            )
        for z in (2.4, 4.4, 6.4):
            for s in (1.2, 3.3):
                _pane(p, face, s - 0.1, s + 0.1, z, z + 0.8, (60, 44, 36))
        _pane(p, face, 0, width, 0, 0.35, ADOBE, k=0.82)
    _parapet(p, g, (4.5, 9.0, 0, 4.5), 8.0)


def _camel(p: Painter, x: float, y: float) -> None:
    """A camel couched on the ground facing left, drawn twice its size: its legs folded under
    its body, its hump under a red striped blanket, its long neck curving up to its head."""
    b = BEAST
    _oval_glaze(p, x - 1.0 * b, y - 0.2 * b, x + 1.2 * b, y + 0.25 * b, CAST, 0.25)
    p.blob(x - 0.85 * b, y - 0.75 * b, x + 0.9 * b, y + 0.05 * b, shade(CAMEL, 0.82))
    p.blob(x - 0.8 * b, y - 0.8 * b, x + 0.75 * b, y - 0.05 * b, CAMEL)
    p.blob(x - 0.35 * b, y - 1.25 * b, x + 0.45 * b, y - 0.55 * b, CAMEL)
    p.polygon(
        [
            (x - 0.4 * b, y - 1.05 * b),
            (x + 0.45 * b, y - 1.05 * b),
            (x + 0.5 * b, y - 0.55 * b),
            (x - 0.45 * b, y - 0.55 * b),
        ],
        BLANKET,
        shade(BLANKET, 0.6),
    )
    for k in range(3):
        yy = y - (0.95 - 0.15 * k) * b
        p.line(
            [(x - 0.42 * b, yy), (x + 0.47 * b, yy)], (226, 196, 90) if k % 2 == 0 else (60, 60, 90)
        )
    neck = [
        (x - 0.7 * b, y - 0.55 * b),
        (x - 1.05 * b, y - 0.9 * b),
        (x - 1.2 * b, y - 1.4 * b),
        (x - 1.05 * b, y - 1.45 * b),
        (x - 0.9 * b, y - 1.0 * b),
        (x - 0.55 * b, y - 0.75 * b),
    ]
    p.polygon(neck, CAMEL, shade(CAMEL, 0.7))
    p.blob(x - 1.55 * b, y - 1.65 * b, x - 1.0 * b, y - 1.35 * b, CAMEL)
    p.blob(x - 1.35 * b, y - 1.6 * b, x - 1.25 * b, y - 1.52 * b, (40, 32, 28))
    for dx in (-0.6, -0.1, 0.4):
        p.line([(x + dx * b, y), (x + (dx + 0.35) * b, y + 0.02 * b)], shade(CAMEL, 0.6))


def _draw_well(p: Painter, f: Frame, u: float, v: float) -> None:
    """A well with a round curb of mud brick, two posts and a beam over it with a wooden pulley,
    its rope down to a leather bucket on the curb."""
    x, y = f.at(u, v)
    r = 0.9 * M
    _turned(p, x, y, [(0, r), (0.8 * M, r)], ADOBE, (54, 48, 44))
    for dx in (-r, r):
        _bar(p, (x + dx, y - 0.4 * M), (x + dx, y - 2.6 * M), 0.12 * M, PALM_BEAM)
    _bar(p, (x - r - 0.2 * M, y - 2.6 * M), (x + r + 0.2 * M, y - 2.6 * M), 0.12 * M, PALM_BEAM)
    p.blob(x - 0.2 * M, y - 2.6 * M, x + 0.2 * M, y - 2.2 * M, (130, 100, 70))
    _bar(p, (x, y - 2.3 * M), (x, y - 1.2 * M), 0.03 * M, (150, 130, 100))
    _turned(p, x + 0.3 * M, y - 0.8 * M, [(0, 0.18 * M), (0.35 * M, 0.22 * M)], (120, 80, 52))


def date_oasis() -> Sprite:
    """A date grower's place round a sandy yard open to the palms: on one side the house of mud
    brick, its flat roof behind a parapet with merlons and dates drying on mats on it, the ends
    of its palm-trunk beams sticking out and a blue door to the yard; on the other the tall date
    store with slits for air; in the yard a well with its pulley, baskets of dates, a camel
    couched under its striped blanket and two date palms."""
    rng = random.Random(1849)
    p = Painter(64, 62, (32, 46))
    f = SITE
    grounds.lay_ground(
        p,
        f,
        [
            (-2.6, -8.6),
            (-1.0, -3.6),
            (0.0, 1.6),
            (3.6, 2.6),
            (8.6, 2.6),
            (9.0, -0.6),
            (6.4, -4.0),
            (2.0, -7.6),
            (-0.6, -9.4),
        ],
        "sand",
        fray=0.7,
        seed=59,
    )
    _palm(p, *f.at(-12.6, -3.4), 9.5, 1.0, DATES)
    _palm(p, *f.at(10.6, 9.6), 10.0, -1.0, DATES)
    _date_store(p, f, -0.6, 3.6, rng)
    _adobe_house(p, f, -9.2, -10.6, rng)
    _draw_well(p, f, 4.6, -1.0)
    for su, sv in ((0.4, -2.4), (1.0, -2.0)):
        _basket(p, *f.at(su, sv), DATES)
    _camel(p, *f.at(2.0, -6.4))
    return p.sprite()
