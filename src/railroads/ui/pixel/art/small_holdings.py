"""Small holdings standing in one sixth of a hex, built like models on a layout and measured in
metres by the house (parts.METRE): a beekeeper's garden with its bee shelter of straw skeps, and a
frankincense grove with its dry-stone hut and the resin sorted on mats."""

import math
import random

from railroads.ui.pixel.art.estates import CAST, WHITE, _end_on_roof, _worn
from railroads.ui.pixel.art.furs_and_cocoa import _cast, _oval_glaze
from railroads.ui.pixel.art.homes import Face, Frame, Wall, _hall, _pane, _rod, _rubble, _shadow
from railroads.ui.pixel.art.painter import RGB, Painter, Sprite, shade
from railroads.ui.pixel.art.parts import BEAST, METRE, _bar, _turned
from railroads.ui.pixel.art.yards import SITE

M = METRE

SKEP: RGB = (214, 172, 84)
SHELTER_OAK: RGB = (120, 90, 62)
SHELTER_TILE: RGB = (160, 78, 56)
HIVE_WHITE: RGB = (236, 234, 224)
HONEY: RGB = (218, 152, 40)
LAVENDER: RGB = (150, 120, 196)
HOLLYHOCK: tuple[RGB, ...] = ((214, 84, 120), (236, 200, 214), (196, 40, 70))
STEM_GREEN: tuple[RGB, RGB, RGB] = ((52, 92, 46), (76, 122, 58), (112, 156, 80))
BEE: RGB = (60, 50, 30)


def _skep(p: Painter, x: float, y: float, size: float = 1.0) -> None:
    """A straw skep standing on (x, y): a dome of coiled straw 0.6 m high with its coils showing,
    lit on the left, and a dark entrance at its foot."""
    w, h = 0.36 * M * size, 0.62 * M * size
    p.ellipse(x - w, y - h, x + w, y + 0.12 * M * size, shade(SKEP, 0.82))
    p.blob(x - w, y - h, x + w * 0.4, y + 0.04 * M * size, SKEP)
    for k in range(1, 5):
        t = k / 5
        hw = w * (0.55 + 0.45 * math.sin(math.pi * t / 1.1))
        yy = y - h * (1 - t) + 0.02 * M
        p.line([(x - hw, yy), (x + hw, yy)], shade(SKEP, 0.62))
    p.blob(
        x - 0.08 * M * size,
        y - 0.14 * M * size,
        x + 0.08 * M * size,
        y + 0.02 * M * size,
        (54, 40, 30),
    )


def _bee_shelter(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """A bee shelter 4 m long and 1.4 m deep of oak boards, open along its front on two shelves
    each holding three straw skeps, under a little roof of red tiles running back from its
    gable."""
    long, deep, high, rise = 2.4, 7.0, 3.6, 1.4
    g = Frame(*f.at(u, v))
    _cast(p, g, (0, long, 0, deep), high + rise, 0.2)
    back = Face(g, 0, 0, False)
    _pane(p, back, 0, deep, 0, high, shade(SHELTER_OAK, 0.8))
    _shadow(p, back, 0, deep, 0, high, 0.42)
    front = Face(g, long, 0, False)
    for z in (0.9, 2.2):
        _rod(p, Face(g, long - 0.05, 0, False), (0.1, z), (deep - 0.1, z), 0.16, SHELTER_OAK, 0.1)
        for k in range(3):
            x, y = Face(g, long * 0.6, 0, False).at(1.1 + 2.3 * k, z + 0.08)
            _skep(p, x, y, 2.2)
    gable, _ = _hall(p, g, (0, long, 0, 0.12), 0, high, SHELTER_OAK)
    s = 0.15
    while s < long:
        _rod(p, gable, (s, 0), (s, high), 0.03, shade(SHELTER_OAK, 0.7))
        s += 0.25
    for s in (0.05, deep - 0.05):
        _rod(p, front, (s, 0), (s, high), 0.12, SHELTER_OAK)
    _end_on_roof(
        p,
        g,
        long,
        deep,
        high,
        rise,
        SHELTER_TILE,
        "plain",
        SHELTER_OAK,
        rng,
        eave=0.3,
        verge=0.2,
        board=shade(SHELTER_OAK, 0.8),
    )


def _box_hive(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """A white-painted box hive on a stand of stone: a brood box and two shallow supers stepped
    out at their foot, and a gabled lid, its entrance and landing board at the front; drawn
    twice its size so it reads, as the animals are (parts.BEAST)."""
    g = Frame(*f.at(u, v))
    _cast(p, g, (0, 1.2, 0, 1.2), 2.6, 0.3)
    _hall(p, g, (-0.1, 1.3, -0.1, 1.3), 0, 0.4, (150, 144, 132), (170, 164, 150))
    z = 0.4
    for tall in (0.72, 0.4, 0.4):
        _hall(p, g, (-0.08, 1.28, -0.08, 1.28), z, z + 0.08, HIVE_WHITE, HIVE_WHITE)
        lit, side = _hall(p, g, (0, 1.2, 0, 1.2), z + 0.08, z + tall, HIVE_WHITE, HIVE_WHITE)
        _rod(p, lit, (0, z + 0.1), (1.2, z + 0.1), 0.04, shade(HIVE_WHITE, 0.7))
        _rod(p, side, (0, z + 0.1), (1.2, z + 0.1), 0.04, shade(HIVE_WHITE, 0.6))
        z += tall
    ridge = [g.at(-0.12, 0.6, z + 0.5), g.at(1.32, 0.6, z + 0.5)]
    p.polygon(
        [g.at(-0.12, -0.12, z), g.at(1.32, -0.12, z), ridge[1], ridge[0]],
        shade(HIVE_WHITE, 0.95),
        shade(HIVE_WHITE, 0.55),
    )
    p.polygon(
        [g.at(1.32, -0.12, z), g.at(1.32, 1.32, z), ridge[1]],
        shade(HIVE_WHITE, 0.74),
        shade(HIVE_WHITE, 0.5),
    )
    face = Face(g, 0, 0, True)
    _pane(p, face, 0.3, 0.9, 0.5, 0.62, (54, 46, 40))
    p.polygon(
        [
            face.at(0.22, 0.48, 0),
            face.at(0.98, 0.48, 0),
            face.at(0.98, 0.48, 0.36),
            face.at(0.22, 0.48, 0.36),
        ],
        shade(HIVE_WHITE, 1.05),
        shade(HIVE_WHITE, 0.6),
    )


def _flower_border(
    p: Painter, f: Frame, spots: list[tuple[float, float, str]], rng: random.Random
) -> None:
    """Clumps of lavender and tall hollyhocks the bees work, at `spots` (u, v, kind)."""
    for u, v, kind in sorted(spots, key=lambda s: s[0] - s[1]):
        x, y = f.at(u, v)
        if kind == "lavender":
            r = 0.8 * M
            p.blob(x - r, y - r * 0.9, x + r, y + r * 0.25, (110, 128, 100))
            p.blob(x - r * 0.8, y - r * 0.9, x + r * 0.3, y - r * 0.2, (138, 154, 120))
            for _ in range(26):
                fx, fy = x + rng.uniform(-0.95, 0.95) * r, y - rng.uniform(0.4, 1.4) * r
                p.blob(
                    fx - 0.05 * M,
                    fy - 0.16 * M,
                    fx + 0.05 * M,
                    fy,
                    shade(LAVENDER, rng.uniform(0.8, 1.15)),
                )
        else:
            tall = rng.uniform(1.4, 1.9) * M
            _bar(p, (x, y), (x + 0.05 * M, y - tall), 0.06 * M, STEM_GREEN[0])
            colour = rng.choice(HOLLYHOCK)
            for k in range(5):
                hy = y - tall * (0.45 + 0.11 * k)
                r = 0.13 * M
                p.blob(
                    x - r + 0.03 * M * k,
                    hy - r,
                    x + r + 0.03 * M * k,
                    hy + r,
                    shade(colour, 0.85 + 0.06 * k),
                )
            p.blob(x - 0.2 * M, y - 0.35 * M, x + 0.2 * M, y, STEM_GREEN[1])


def _beekeeper(p: Painter, x: float, y: float) -> None:
    """A beekeeper standing at (x, y) in white, a broad hat with its veil down over his face and
    shoulders, holding a smoker puffing a wisp of smoke, drawn at the size the animals are so he
    reads (parts.BEAST)."""
    b = BEAST * 0.9
    _oval_glaze(p, x - 0.3 * b, y - 0.08 * b, x + 0.45 * b, y + 0.1 * b, CAST, 0.25)
    for dx in (-0.1, 0.1):
        _bar(p, (x + dx * b, y), (x + dx * b, y - 0.75 * b), 0.14 * b, shade(WHITE, 0.82))
    _bar(p, (x, y - 0.7 * b), (x, y - 1.35 * b), 0.36 * b, WHITE)
    _bar(p, (x + 0.12 * b, y - 1.28 * b), (x + 0.12 * b, y - 0.78 * b), 0.1 * b, shade(WHITE, 0.8))
    _bar(p, (x - 0.12 * b, y - 1.3 * b), (x - 0.32 * b, y - 0.95 * b), 0.1 * b, WHITE)
    sx, sy = x - 0.38 * b, y - 0.92 * b
    _turned(p, sx, sy + 0.18 * b, [(0, 0.07 * b), (0.22 * b, 0.07 * b)], (150, 152, 156))
    p.polygon(
        [(sx - 0.07 * b, sy - 0.04 * b), (sx + 0.07 * b, sy - 0.04 * b), (sx, sy - 0.14 * b)],
        (120, 122, 126),
    )
    for k in range(4):
        t = k / 3
        cx, cy = sx - 0.1 * b - 0.25 * b * t, sy - 0.2 * b - 0.35 * b * t
        rr = (0.05 + 0.06 * t) * b
        p.glaze(
            [
                (cx + rr * math.cos(a), cy + rr * math.sin(a))
                for a in [2 * math.pi * i / 8 for i in range(8)]
            ],
            (226, 226, 230),
            0.55 - 0.1 * k,
        )
    hx, hy = x, y - 1.48 * b
    p.polygon(
        [
            (hx - 0.2 * b, hy + 0.12 * b),
            (hx + 0.2 * b, hy + 0.12 * b),
            (hx + 0.16 * b, hy - 0.12 * b),
            (hx - 0.16 * b, hy - 0.12 * b),
        ],
        (226, 226, 220),
        (180, 180, 176),
    )
    p.polygon(
        [
            (hx - 0.1 * b, hy + 0.04 * b),
            (hx + 0.1 * b, hy + 0.04 * b),
            (hx + 0.08 * b, hy - 0.1 * b),
            (hx - 0.08 * b, hy - 0.1 * b),
        ],
        (60, 62, 66),
    )
    p.ellipse(hx - 0.3 * b, hy - 0.18 * b, hx + 0.3 * b, hy - 0.06 * b, (210, 190, 140))
    p.blob(hx - 0.14 * b, hy - 0.3 * b, hx + 0.14 * b, hy - 0.1 * b, (220, 202, 152))


def _honey_stall(p: Painter, f: Frame, u: float, v: float) -> None:
    """A trestle table by the gate with jars of golden honey on it and a comb on a plate."""
    g = Frame(*f.at(u, v))
    wood = (150, 116, 78)
    for su in (0.1, 1.5):
        for sv in (0.1, 0.6):
            x, y = g.at(su, sv)
            _bar(p, (x, y), g.at(su, sv, 0.8), 0.05 * M, shade(wood, 0.8))
    _hall(p, g, (0, 1.6, 0, 0.7), 0.8, 0.86, wood, shade(wood, 1.2))
    for su, sv in ((0.25, 0.25), (0.55, 0.25), (0.85, 0.25), (0.4, 0.5), (0.7, 0.5)):
        x, y = g.at(su, sv, 0.86)
        _turned(p, x, y, [(0, 0.09 * M), (0.22 * M, 0.09 * M)], HONEY, (232, 224, 210))
        p.blob(x - 0.06 * M, y - 0.16 * M, x - 0.01 * M, y - 0.08 * M, shade(HONEY, 1.35))
    x, y = g.at(1.25, 0.35, 0.86)
    p.ellipse(x - 0.22 * M, y - 0.08 * M, x + 0.22 * M, y + 0.08 * M, (232, 232, 226))
    p.polygon(
        [
            (x - 0.15 * M, y - 0.02 * M),
            (x + 0.12 * M, y - 0.08 * M),
            (x + 0.15 * M, y + 0.02 * M),
            (x - 0.12 * M, y + 0.06 * M),
        ],
        shade(HONEY, 1.15),
    )


def _bees(p: Painter, spots: list[tuple[float, float]], rng: random.Random) -> None:
    """Little clouds of bees about the hives, each bee a dark speck with a glint of wing."""
    for x, y in spots:
        for _ in range(7):
            bx, by = x + rng.uniform(-0.8, 0.8) * M, y + rng.uniform(-0.6, 0.3) * M
            p.blob(bx - 0.05 * M, by - 0.04 * M, bx + 0.05 * M, by + 0.04 * M, BEE)
            if rng.random() < 0.3:
                p.blob(bx - 0.04 * M, by - 0.1 * M, bx + 0.04 * M, by - 0.05 * M, (230, 230, 236))


def beekeeper() -> Sprite:
    """A beekeeper's garden: a bee shelter of oak boards under red tiles holding two shelves of
    straw skeps, a row of white box hives on their legs, borders of lavender and tall hollyhocks
    the bees work, little clouds of bees about the hives, the beekeeper in his white veil with a
    smoking smoker, and a trestle of honey jars and comb by the way in."""
    rng = random.Random(1851)
    p = Painter(36, 30, (18, 20))
    f = SITE
    _worn(
        p,
        [(-3.0, -1.6), (1.0, -1.2), (5.4, 1.8), (6.0, 4.6), (3.8, 5.0), (0.0, 1.6), (-3.6, 0.0)],
        73,
    )
    _flower_border(
        p,
        f,
        [
            (-8.6, 7.0, "hollyhock"),
            (-7.6, 8.0, "hollyhock"),
            (-6.6, 8.8, "lavender"),
            (-9.0, 5.2, "lavender"),
        ],
        rng,
    )
    _bee_shelter(p, f, -6.6, 1.6, rng)
    for u, v in ((-1.0, 7.4), (2.0, 6.6), (5.0, 5.8)):
        _box_hive(p, f, u, v, rng)
    _flower_border(
        p,
        f,
        [
            (8.4, 4.2, "lavender"),
            (9.0, 2.4, "lavender"),
            (8.2, -0.6, "hollyhock"),
            (-1.8, -4.4, "lavender"),
            (0.4, -5.0, "lavender"),
        ],
        rng,
    )
    _bees(p, [f.at(-0.4, 7.4, 3.0), f.at(3.0, 6.4, 3.2), f.at(-5.0, 4.0, 3.0)], rng)
    _honey_stall(p, f, 2.4, -3.0)
    _beekeeper(p, *f.at(3.0, 2.4))
    return p.sprite()


PALE_STONE: RGB = (204, 192, 166)
DRY_STONE: RGB = (176, 164, 140)
BOSWELLIA_BARK: RGB = (150, 136, 116)
PEELING: RGB = (214, 204, 182)
BOSWELLIA_LEAF: tuple[RGB, RGB, RGB] = ((86, 104, 60), (118, 134, 76), (156, 168, 100))
FRANKINCENSE: tuple[RGB, ...] = ((244, 238, 214), (236, 220, 166), (214, 178, 104))
MAT: RGB = (196, 170, 116)
DONKEY: RGB = (132, 118, 104)
PANNIER: RGB = (176, 140, 86)


def _frankincense_tree(p: Painter, x: float, y: float, tall: float, rng: random.Random) -> None:
    """A frankincense tree `tall` metres high on (x, y): a short, knotted trunk of pale papery
    bark forking low into crooked limbs, small sparse tufts of crinkled leaves at their ends, and
    tears of white resin weeping from the cuts in its bark."""
    m = M
    _oval_glaze(
        p,
        x - 0.4 * tall * m,
        y - 0.12 * tall * m,
        x + 0.55 * tall * m,
        y + 0.15 * tall * m,
        CAST,
        0.22,
    )
    fork = 0.3 * tall * m
    _bar(p, (x - 0.1 * m, y), (x + 0.05 * m, y - fork), 0.5 * m, BOSWELLIA_BARK)
    _bar(p, (x - 0.26 * m, y), (x - 0.12 * m, y - fork), 0.16 * m, shade(BOSWELLIA_BARK, 1.2))
    _bar(p, (x + 0.15 * m, y), (x + 0.2 * m, y - fork * 0.8), 0.1 * m, shade(BOSWELLIA_BARK, 0.7))
    for _ in range(4):
        ly = y - rng.uniform(0.15, 0.9) * fork
        p.blob(
            x - 0.15 * m, ly - 0.05 * m, x + 0.05 * m, ly + 0.05 * m, shade(BOSWELLIA_BARK, 0.82)
        )
    ends = []
    for dx, up in ((-0.42, 0.62), (-0.12, 0.85), (0.2, 0.78), (0.45, 0.58)):
        end = (x + dx * tall * m * rng.uniform(0.85, 1.1), y - up * tall * m)
        mid = ((x + end[0]) / 2 + dx * 0.5 * m, (y - fork + end[1]) / 2 + 0.25 * m)
        _bar(p, (x, y - fork), mid, 0.18 * m, BOSWELLIA_BARK)
        _bar(p, mid, end, 0.12 * m, shade(BOSWELLIA_BARK, 0.92))
        ends.append(end)
    for ex, ey in ends:
        for _ in range(22):
            lx, ly = ex + rng.uniform(-1.0, 1.0) * m, ey + rng.uniform(-0.7, 0.35) * m
            r = rng.uniform(0.16, 0.28) * m
            p.blob(
                lx - r,
                ly - r * 0.7,
                lx + r,
                ly + r * 0.7,
                BOSWELLIA_LEAF[2] if ly < ey - 0.1 * m else rng.choice(BOSWELLIA_LEAF[:2]),
            )
    for k in range(5):
        tx = x + rng.uniform(-0.15, 0.1) * m
        ty = y - fork * (0.2 + 0.16 * k)
        p.blob(tx - 0.08 * m, ty - 0.05 * m, tx + 0.06 * m, ty + 0.12 * m, FRANKINCENSE[k % 2])
        p.blob(tx - 0.04 * m, ty - 0.04 * m, tx, ty, (255, 252, 240))


def _stone_hut(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """The harvesters' hut 4 by 3 m of dry stone laid without mortar, its flat roof of palm
    trunks and matting weighted with stones, a low wooden door turned to the mats."""
    long, deep, high = 4.0, 5.0, 2.6
    g = Frame(*f.at(u, v))
    _cast(p, g, (0, long, 0, deep), high)
    gable, front = _hall(p, g, (0, long, 0, deep), 0, high, DRY_STONE, MAT)
    for face, width in ((gable, long), (front, deep)):
        _rubble(p, Wall(face, width, high), 0, high, rng)
        _pane(p, face, 0, width, high - 0.12, high, shade(MAT, 0.9))
        s = 0.3
        while s < width:
            _bar(
                p,
                face.at(s, high - 0.06),
                face.at(s, high - 0.06, 0.3),
                0.1 * M,
                face.tone(SHELTER_OAK),
            )
            s += 0.7
    _pane(p, front, 1.4, 2.3, 0.0, 1.5, (110, 84, 58))
    _rod(p, front, (1.45, 0.75), (2.25, 0.75), 0.04, (80, 60, 42))
    for su, sv in ((0.6, 0.8), (2.2, 1.6), (1.0, 3.0)):
        x, y = g.at(su, sv, high)
        p.blob(
            x - 0.18 * M,
            y - 0.14 * M,
            x + 0.18 * M,
            y + 0.06 * M,
            shade(DRY_STONE, rng.uniform(0.9, 1.1)),
        )


def _resin_mats(p: Painter, f: Frame, u: float, v: float, rng: random.Random) -> None:
    """Woven mats laid on the ground with the gathered resin sorted on them by grade, heaps of
    milky white, pale yellow and amber tears, a basket and the scraper beside them."""
    g = Frame(*f.at(u, v))
    a = g.at
    for k, grade in enumerate(FRANKINCENSE):
        su = k * 2.0
        p.polygon([a(su, 0), a(su + 1.7, 0), a(su + 1.7, 2.0), a(su, 2.0)], MAT, shade(MAT, 0.7))
        for j in range(5):
            _bar(
                p,
                a(su + 0.1, 0.3 + 0.35 * j),
                a(su + 1.6, 0.3 + 0.35 * j),
                0.03 * M,
                shade(MAT, 0.82),
            )
        x, y = a(su + 0.85, 1.0)
        p.blob(x - 0.6 * M, y - 0.42 * M, x + 0.6 * M, y + 0.14 * M, shade(grade, 0.84))
        for _ in range(26):
            tx, ty = x + rng.uniform(-0.55, 0.55) * M, y - rng.uniform(0.0, 0.42) * M
            r = 0.07 * M
            p.blob(tx - r, ty - r, tx + r, ty + r, shade(grade, rng.uniform(0.95, 1.15)))
    bx, by = a(6.4, 0.6)
    _turned(p, bx, by, [(0, 0.42 * M), (0.6 * M, 0.5 * M)], PANNIER)
    p.ellipse(bx - 0.45 * M, by - 0.72 * M, bx + 0.45 * M, by - 0.48 * M, FRANKINCENSE[1])
    _bar(p, a(0.2, -0.4), a(1.2, -0.2), 0.04 * M, (120, 96, 66))
    _bar(p, a(1.2, -0.2), a(1.3, -0.1), 0.1 * M, (150, 150, 150))


def _donkey(p: Painter, x: float, y: float) -> None:
    """A grey-brown donkey standing at (x, y) facing left with panniers slung over its back,
    drawn twice its size (parts.BEAST)."""
    b = BEAST
    _oval_glaze(p, x - 0.7 * b, y - 0.1 * b, x + 0.9 * b, y + 0.15 * b, CAST, 0.25)
    for dx in (-0.45, -0.3, 0.35, 0.5):
        tone = 0.75 if dx in (-0.3, 0.5) else 1.0
        _bar(p, (x + dx * b, y), (x + dx * b, y - 0.55 * b), 0.09 * b, shade(DONKEY, tone))
    p.blob(x - 0.6 * b, y - 0.95 * b, x + 0.62 * b, y - 0.45 * b, DONKEY)
    p.blob(x - 0.5 * b, y - 0.95 * b, x + 0.3 * b, y - 0.75 * b, shade(DONKEY, 1.12))
    p.blob(x - 0.55 * b, y - 0.62 * b, x + 0.55 * b, y - 0.45 * b, shade(DONKEY, 1.3))
    _bar(p, (x - 0.5 * b, y - 0.82 * b), (x - 0.78 * b, y - 1.2 * b), 0.2 * b, DONKEY)
    p.blob(x - 1.05 * b, y - 1.3 * b, x - 0.68 * b, y - 1.05 * b, DONKEY)
    p.blob(x - 1.08 * b, y - 1.2 * b, x - 0.92 * b, y - 1.06 * b, (220, 214, 200))
    for ex in (-0.78, -0.7):
        p.polygon(
            [
                (x + ex * b, y - 1.25 * b),
                (x + (ex + 0.06) * b, y - 1.55 * b),
                (x + (ex + 0.1) * b, y - 1.25 * b),
            ],
            shade(DONKEY, 0.85),
        )
    p.line([(x + 0.6 * b, y - 0.85 * b), (x + 0.72 * b, y - 0.5 * b)], shade(DONKEY, 0.6))
    for dx, tone in ((-0.15, 0.85), (0.25, 1.0)):
        p.polygon(
            [
                (x + (dx - 0.2) * b, y - 1.0 * b),
                (x + (dx + 0.2) * b, y - 1.0 * b),
                (x + (dx + 0.17) * b, y - 0.55 * b),
                (x + (dx - 0.17) * b, y - 0.55 * b),
            ],
            shade(PANNIER, tone),
            shade(PANNIER, 0.6),
        )
    p.ellipse(x - 0.1 * b, y - 1.1 * b, x + 0.42 * b, y - 0.98 * b, FRANKINCENSE[0])


def incense_grove() -> Sprite:
    """A frankincense grove on its stony ground: three low, gnarled trees of pale papery bark
    with sparse tufts of crinkled leaves, white tears of resin weeping from the cuts in their
    trunks; the harvesters' hut of dry stone under a flat roof of palm trunks; the resin sorted
    by grade on woven mats, milky white, pale yellow and amber, with a basket and the scraper;
    and a donkey waiting with its panniers."""
    rng = random.Random(1840)
    p = Painter(38, 34, (19, 24))
    f = SITE
    _worn(p, [(-2.4, -2.6), (1.4, -3.0), (3.6, -1.0), (3.0, 1.0), (-1.6, 1.0)], 79)
    for su, sv in ((-9.0, 4.0), (8.6, -4.0), (-4.0, -7.6), (9.6, 6.0), (-8.4, -3.0)):
        x, y = f.at(su, sv)
        for _ in range(3):
            r = rng.uniform(0.15, 0.3) * M
            sx, sy = x + rng.uniform(-0.6, 0.6) * M, y + rng.uniform(-0.3, 0.3) * M
            p.blob(
                sx - r,
                sy - r * 0.7,
                sx + r,
                sy + r * 0.4,
                shade(PALE_STONE, rng.uniform(0.85, 1.1)),
            )
    _frankincense_tree(p, *f.at(-6.0, 7.0), 7.0, rng)
    _stone_hut(p, f, -8.4, -2.2, rng)
    _frankincense_tree(p, *f.at(7.0, 5.4), 6.4, rng)
    _resin_mats(p, f, -2.0, -4.2, rng)
    _donkey(p, *f.at(6.0, -2.4))
    _frankincense_tree(p, *f.at(-1.4, -8.4), 6.0, rng)
    return p.sprite()
